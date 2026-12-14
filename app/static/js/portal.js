(function () {
  "use strict";

  // 1. 为所有代码块自动注入复制按钮（包括 Markdown 渲染出来的 <pre>）
  function attachCopyButtons() {
    document.querySelectorAll("[data-copy-target]").forEach(function (btn) {
      if (btn.dataset.bound === "1") return;
      btn.dataset.bound = "1";
      btn.addEventListener("click", function () {
        var text = btn.getAttribute("data-copy-text") || "";
        if (!text) {
          var wrap = btn.closest(".code-block-wrap");
          var codeEl = wrap ? wrap.querySelector("code, pre") : null;
          text = codeEl ? codeEl.textContent.trim() : "";
        }
        copyText(text, btn);
      });
    });

    document.querySelectorAll(".markdown-body pre").forEach(function (pre) {
      if (pre.parentElement && pre.parentElement.classList.contains("code-block-wrap")) return;
      var wrapper = document.createElement("div");
      wrapper.className = "code-block-wrap my-2";
      pre.parentNode.insertBefore(wrapper, pre);
      wrapper.appendChild(pre);

      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-sm btn-outline-light copy-btn";
      btn.textContent = "复制";
      btn.setAttribute("aria-label", "复制代码");
      btn.addEventListener("click", function () {
        copyText(pre.textContent.trim(), btn);
      });
      wrapper.appendChild(btn);
    });
  }

  function copyText(text, btn) {
    if (!text) return;
    var original = btn.textContent;
    var done = function () {
      btn.textContent = "已复制";
      btn.classList.remove("btn-outline-light");
      btn.classList.add("btn-success");
      setTimeout(function () {
        btn.textContent = original;
        btn.classList.remove("btn-success");
        btn.classList.add("btn-outline-light");
      }, 1500);
    };

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(function () {
        fallbackCopy(text, done);
      });
    } else {
      fallbackCopy(text, done);
    }
  }

  function fallbackCopy(text, onDone) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      onDone();
    } catch (e) {
      // ignore
    }
    document.body.removeChild(ta);
  }

  // 2. 顶部全局搜索框：`/` 快捷键聚焦 + 实时 /api/search 下拉建议
  function initGlobalSearch() {
    var input = document.getElementById("global-search-input");
    var dropdown = document.getElementById("global-search-dropdown");
    if (!input || !dropdown) return;

    var timer = null;
    var controller = null;
    function closeSuggestions() {
      clearTimeout(timer);
      if (controller) controller.abort();
      dropdown.classList.add("d-none");
      dropdown.innerHTML = "";
    }

    document.addEventListener("keydown", function (e) {
      if (e.key === "/" && !isEditable(document.activeElement)) {
        e.preventDefault();
        input.focus();
        input.select();
      } else if (e.key === "Escape") {
        closeSuggestions();
      }
    });

    input.addEventListener("input", scheduleSearch);
    input.addEventListener("compositionend", scheduleSearch);
    function scheduleSearch(event) {
      closeSuggestions();
      var q = input.value.trim();
      if (!q || event.isComposing) return;
      timer = setTimeout(function () {
        controller = new AbortController();
        var signal = controller.signal;
        fetch("/api/search?limit=8&q=" + encodeURIComponent(q), { signal: signal })
          .then(function (resp) {
            if (!resp.ok) throw new Error("search failed");
            return resp.json();
          })
          .then(function (data) {
            if (!signal.aborted) renderDropdown(dropdown, data.items, q);
          })
          .catch(function () {
            if (signal.aborted) return;
            dropdown.innerHTML =
              '<div class="p-3 text-danger small">搜索服务暂时不可用，请按回车前往服务目录查看。</div>';
            dropdown.classList.remove("d-none");
          });
      }, 180);
    }

    document.addEventListener("click", function (e) {
      if (!input.contains(e.target) && !dropdown.contains(e.target)) {
        closeSuggestions();
      }
    });
  }

  function renderDropdown(dropdown, items, q) {
    if (!items.length) {
      dropdown.innerHTML =
        '<div class="p-3 text-muted small">未找到与「' +
        escapeHtml(q) +
        '」匹配的服务，按回车查看完整目录。</div>';
      dropdown.classList.remove("d-none");
      return;
    }

    var html = items
      .map(function (item) {
        return (
          '<a class="search-dropdown-item" href="' +
          escapeHtml(item.url) +
          '">' +
          '<div class="d-flex justify-content-between align-items-center">' +
          '<span class="fw-semibold">' +
          escapeHtml(item.title) +
          "</span>" +
          '<span class="badge text-bg-light border">' +
          escapeHtml(item.type_label) +
          "</span>" +
          "</div>" +
          '<div class="small text-muted text-truncate">' +
          escapeHtml(item.summary) +
          "</div>" +
          "</a>"
        );
      })
      .join("");

    dropdown.innerHTML = html;
    dropdown.classList.remove("d-none");
  }

  function isEditable(el) {
    if (!el) return false;
    var tag = el.tagName;
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el.isContentEditable;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  document.addEventListener("DOMContentLoaded", function () {
    attachCopyButtons();
    initGlobalSearch();
  });
})();
