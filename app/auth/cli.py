import click
from flask.cli import AppGroup
from werkzeug.security import generate_password_hash

auth_cli = AppGroup("auth", help="认证与本地账号辅助命令")


@auth_cli.command("hash-password")
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True, help="要生成哈希的明文密码")
def hash_password(password: str) -> None:
    """生成用于 LOCAL_USERS_FILE / LOCAL_USERS_JSON 的安全密码哈希。"""
    click.echo(generate_password_hash(password))
