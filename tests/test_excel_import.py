import io
from pathlib import Path
import zipfile

from openpyxl import Workbook, load_workbook
import pytest

from app.content_engine import FileContentRepository
from app.content_engine.excel_import import generate_excel_template


def test_import_page_and_template_download(client):
    resp = client.get("/import")
    assert resp.status_code == 200
    assert "Excel 批量导入" in resp.get_data(as_text=True)

    tpl_resp = client.get("/import/template")
    assert tpl_resp.status_code == 200
    assert "spreadsheetml" in tpl_resp.headers["Content-Type"]

    wb = load_workbook(io.BytesIO(tpl_resp.data), read_only=True)
    for name in ("images", "ansible", "platforms", "tools"):
        assert name in wb.sheetnames
    wb.close()


def test_upload_template_produces_valid_zip_and_passes_repo_validation(client, temp_content_dir: Path):
    # 直接使用模板中的示例行（均不与现有内容 ID 冲突）上传测试
    tpl_resp = client.get("/import/template")
    resp = client.post(
        "/import",
        data={
            "file": (io.BytesIO(tpl_resp.data), "import.xlsx"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert resp.headers["Content-Type"] == "application/zip"

    zf = zipfile.ZipFile(io.BytesIO(resp.data))
    names = zf.namelist()
    assert "content/images/redis-base.md" in names
    assert "content/ansible/restart-nginx.md" in names
    assert "content/platforms/eks-example.md" in names
    assert "content/tools/nexus-repo.md" in names

    # 将生成的 md 解压到临时 content 目录，验证 FileContentRepository 能全部校验通过
    for member in names:
        rel = member.removeprefix("content/")
        target = temp_content_dir / rel
        target.write_bytes(zf.read(member))

    repo = FileContentRepository(temp_content_dir)
    repo.reload()
    assert repo.get_item("images", "redis-base") is not None
    assert repo.get_item("ansible", "restart-nginx") is not None


def test_upload_invalid_excel_reports_sheet_row_field(client):
    wb = Workbook()
    ws = wb.active
    ws.title = "images"
    ws.append(["id", "title", "summary", "tags", "owner", "status", "updated_at"])
    ws.append(["bad-img", "缺少必填字段", "desc", "tag1", "ops", "active", "2026-12-10"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    resp = client.post(
        "/import",
        data={"file": (buf, "bad.xlsx")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "校验未通过" in html
    assert "[images]" in html
    assert "第 2 行" in html
    assert "registry" in html


def test_upload_existing_id_blocked_unless_overwrite_checked(client):
    wb = Workbook()
    ws = wb.active
    ws.title = "images"
    ws.append([
        "id", "title", "summary", "tags", "owner", "status", "updated_at",
        "registry", "repository", "digest", "arch", "size", "base_image",
        "scan_status", "platforms", "pull_command", "usage_notes",
    ])
    ws.append([
        "nginx-base", "覆盖测试", "summary", "1.0", "ops", "active", "2026-12-10",
        "TODO", "base/nginx", "sha256:TODO", "linux/amd64", "50MB", "nginx:alpine",
        "passed", "SKS", "docker pull TODO", "notes",
    ])
    buf = io.BytesIO()
    wb.save(buf)
    raw = buf.getvalue()

    resp_block = client.post(
        "/import",
        data={"file": (io.BytesIO(raw), "dup.xlsx")},
        content_type="multipart/form-data",
    )
    assert "允许覆盖已有条目" in resp_block.get_data(as_text=True)

    resp_allow = client.post(
        "/import",
        data={"file": (io.BytesIO(raw), "dup.xlsx"), "allow_overwrite": "y"},
        content_type="multipart/form-data",
    )
    assert resp_allow.status_code == 200
    assert resp_allow.headers["Content-Type"] == "application/zip"


def _upload_template(client, wb):
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    buf.seek(0)
    return client.post("/import", data={"file": (buf, "import.xlsx"), "allow_overwrite": "y"})


def test_overwrite_cannot_move_item_to_another_sheet(client):
    wb = load_workbook(io.BytesIO(generate_excel_template()))
    wb["tools"]["A3"] = "nginx-base"
    resp = _upload_template(client, wb)
    html = resp.get_data(as_text=True)
    assert resp.mimetype == "text/html"
    assert "[tools]" in html and "images" in html and "禁止跨分类覆盖" in html


@pytest.mark.parametrize("item_id,message", [
    ("nginx-base", "与目标文件名"),
    ("other-name", "已被 ID"),
])
def test_overwrite_respects_actual_file_path(client, temp_content_dir, item_id, message):
    images = temp_content_dir / "images"
    (images / "nginx-base.md").rename(images / "other-name.md")
    repo = FileContentRepository(temp_content_dir)
    repo.reload()
    client.application.extensions["content_repo"] = repo
    wb = load_workbook(io.BytesIO(generate_excel_template()))
    wb["images"]["A3"] = item_id
    resp = _upload_template(client, wb)
    assert message in resp.get_data(as_text=True)


def test_excel_required_fields_do_not_use_markdown_defaults(client):
    wb = load_workbook(io.BytesIO(generate_excel_template()))
    wb["tools"]["F3"] = None
    wb["images"].delete_cols(6)
    wb["ansible"]["D3"] = "， ,"
    resp = _upload_template(client, wb)
    html = resp.get_data(as_text=True)
    assert "[tools]" in html and "[images]" in html and "[ansible]" in html
    assert html.count("<code>status</code>：必填字段不能为空") == 2
    assert "<code>tags</code>：必填字段不能为空" in html


def test_upload_non_xlsx_rejected(client):
    resp = client.post(
        "/import",
        data={"file": (io.BytesIO(b"not-excel"), "test.csv")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    assert "仅支持 .xlsx" in resp.get_data(as_text=True)
