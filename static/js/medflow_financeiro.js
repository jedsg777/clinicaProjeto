(function () {
  "use strict";

  function initCashflowTooltips() {
    document.querySelectorAll("[data-fin-chart]").forEach(function (wrap) {
      const tooltip = wrap.querySelector("[data-fin-tooltip]");
      if (!tooltip) return;

      const tMonth = tooltip.querySelector("[data-tt-month]");
      const tRec = tooltip.querySelector("[data-tt-rec]");
      const tDesp = tooltip.querySelector("[data-tt-desp]");
      const tSaldo = tooltip.querySelector("[data-tt-saldo]");
      const tPend = tooltip.querySelector("[data-tt-pend]");
      const tMargem = tooltip.querySelector("[data-tt-margem]");

      function show(el, ev) {
        if (tMonth) tMonth.textContent = el.dataset.month || "";
        if (tRec) tRec.textContent = el.dataset.rec || "";
        if (tDesp) tDesp.textContent = el.dataset.desp || "";
        if (tSaldo) {
          tSaldo.textContent = el.dataset.saldo || "";
          tSaldo.className =
            "mf-fin-tt-val " +
            (el.dataset.saldoPos === "1" ? "is-pos" : "is-neg");
        }
        if (tPend) tPend.textContent = el.dataset.pend || "";
        if (tMargem) tMargem.textContent = (el.dataset.margem || "0") + "%";

        tooltip.classList.add("is-visible");
        position(ev);
      }

      function position(ev) {
        const rect = wrap.getBoundingClientRect();
        const ttRect = tooltip.getBoundingClientRect();
        let x = ev.clientX - rect.left + 14;
        let y = ev.clientY - rect.top - ttRect.height - 10;

        if (x + ttRect.width > rect.width - 8) {
          x = ev.clientX - rect.left - ttRect.width - 14;
        }
        if (x < 8) x = 8;
        if (y < 8) y = ev.clientY - rect.top + 14;

        tooltip.style.left = x + "px";
        tooltip.style.top = y + "px";
      }

      function hide() {
        tooltip.classList.remove("is-visible");
      }

      wrap.querySelectorAll("[data-fin-bar-col]").forEach(function (col) {
        col.addEventListener("mouseenter", function (ev) {
          col.classList.add("is-hovered");
          show(col, ev);
        });
        col.addEventListener("mousemove", position);
        col.addEventListener("mouseleave", function () {
          col.classList.remove("is-hovered");
          hide();
        });
      });
    });
  }

  function initDonutHighlight() {
    document.querySelectorAll("[data-fin-donut]").forEach(function (box) {
      const centerVal = box.querySelector("[data-donut-val]");
      const centerLabel = box.querySelector("[data-donut-label]");
      if (!centerVal || !centerLabel) return;

      const defaultVal = centerVal.dataset.defaultVal || centerVal.textContent;
      const defaultLabel =
        centerLabel.dataset.defaultLabel || centerLabel.textContent;

      function setFocus(code, val, label) {
        centerVal.textContent = val;
        centerLabel.textContent = label;
        box.querySelectorAll("[data-donut-code]").forEach(function (el) {
          el.classList.toggle("is-dimmed", el.dataset.donutCode !== code);
          el.classList.toggle("is-active", el.dataset.donutCode === code);
        });
      }

      function clearFocus() {
        centerVal.textContent = defaultVal;
        centerLabel.textContent = defaultLabel;
        box.querySelectorAll("[data-donut-code]").forEach(function (el) {
          el.classList.remove("is-dimmed", "is-active");
        });
      }

      box.querySelectorAll("[data-donut-code]").forEach(function (el) {
        el.addEventListener("mouseenter", function () {
          setFocus(el.dataset.donutCode, el.dataset.donutVal, el.dataset.donutLabel);
        });
        el.addEventListener("mouseleave", clearFocus);
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCashflowTooltips();
    initDonutHighlight();
  });
})();
