(function () {
  "use strict";

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (let i = 0; i < cookies.length; i++) {
      const part = cookies[i].trim();
      if (part.startsWith(name + "=")) {
        return decodeURIComponent(part.slice(name.length + 1));
      }
    }
    return "";
  }

  function getCsrfToken(pickerEl) {
    const form = pickerEl.closest("form");
    if (form) {
      const tokenInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
      if (tokenInput) return tokenInput.value;
    }
    const anyToken = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (anyToken) return anyToken.value;
    return getCookie("csrftoken");
  }

  function initPicker(pickerEl) {
    const fieldName = pickerEl.dataset.fieldName;
    const searchUrl = pickerEl.dataset.searchUrl;
    const createUrl = pickerEl.dataset.createUrl;
    const defaultColor = pickerEl.dataset.badgeColor || "teal";

    const selectedWrap = pickerEl.querySelector("[data-picker-selected]");
    const emptyHint = pickerEl.querySelector("[data-picker-empty]");
    const searchInput = pickerEl.querySelector("[data-picker-input]");
    const resultsWrap = pickerEl.querySelector("[data-picker-results]");

    let debounceTimer = null;
    let lastItems = [];

    function getSelectedIds() {
      const ids = new Set();
      selectedWrap.querySelectorAll('input[type="hidden"]').forEach(function (inp) {
        ids.add(String(inp.value));
      });
      return ids;
    }

    function updateEmptyHint() {
      if (!emptyHint) return;
      const count = selectedWrap.querySelectorAll('input[type="hidden"]').length;
      emptyHint.style.display = count > 0 ? "none" : "inline";
    }

    function addItem(item) {
      const idStr = String(item.id);
      if (getSelectedIds().has(idStr)) return;

      const cor = item.cor || defaultColor;
      const chip = document.createElement("span");
      chip.className = "mf-picker-chip mf-badge mf-badge-" + cor;
      chip.dataset.itemId = idStr;

      const textSpan = document.createElement("span");
      textSpan.className = "mf-picker-chip-text";
      textSpan.textContent = item.label;

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "mf-picker-chip-remove";
      removeBtn.dataset.removeId = idStr;
      removeBtn.setAttribute("aria-label", "Remover " + item.label);
      removeBtn.innerHTML = "&times;";

      const hiddenInput = document.createElement("input");
      hiddenInput.type = "hidden";
      hiddenInput.name = fieldName;
      hiddenInput.value = idStr;

      chip.appendChild(textSpan);
      chip.appendChild(removeBtn);
      chip.appendChild(hiddenInput);

      selectedWrap.insertBefore(chip, emptyHint);
      updateEmptyHint();
      renderResults(lastItems, searchInput.value.trim());
    }

    function removeItem(idStr) {
      const chip = selectedWrap.querySelector('[data-item-id="' + idStr + '"]');
      if (chip) chip.remove();
      updateEmptyHint();
      renderResults(lastItems, searchInput.value.trim());
    }

    function renderResults(items, query) {
      lastItems = items || [];
      resultsWrap.innerHTML = "";
      const selectedIds = getSelectedIds();

      if (lastItems.length === 0) {
        const emptyMsg = document.createElement("div");
        emptyMsg.className = "mf-picker-status";
        emptyMsg.textContent = query
          ? 'Nenhum item encontrado para "' + query + '".'
          : "Nenhum item cadastrado nesta categoria ainda.";
        resultsWrap.appendChild(emptyMsg);
      } else {
        lastItems.forEach(function (item) {
          const idStr = String(item.id);
          const isSelected = selectedIds.has(idStr);

          const row = document.createElement("div");
          row.className = "mf-picker-row" + (isSelected ? " is-selected" : "");

          const info = document.createElement("div");
          info.className = "mf-picker-row-info";

          const title = document.createElement("div");
          title.className = "mf-picker-row-title";
          title.textContent = item.label;

          const sub = document.createElement("div");
          sub.className = "mf-picker-row-sub";
          sub.textContent = item.sub || "";

          info.appendChild(title);
          if (item.sub) info.appendChild(sub);

          const btn = document.createElement("button");
          btn.type = "button";
          if (isSelected) {
            btn.className = "mf-btn mf-btn-outline mf-btn-sm";
            btn.textContent = "Remover";
            btn.addEventListener("click", function () {
              removeItem(idStr);
            });
          } else {
            btn.className = "mf-btn mf-btn-soft mf-btn-sm";
            btn.textContent = "+ Adicionar";
            btn.addEventListener("click", function () {
              addItem(item);
            });
          }

          row.appendChild(info);
          row.appendChild(btn);
          resultsWrap.appendChild(row);
        });
      }

      if (query) {
        const exactMatch = lastItems.some(function (it) {
          return it.label.toLowerCase() === query.toLowerCase();
        });
        if (!exactMatch) {
          const createRow = document.createElement("div");
          createRow.className = "mf-picker-create-row";

          const createBtn = document.createElement("button");
          createBtn.type = "button";
          createBtn.className = "mf-btn mf-btn-primary mf-btn-sm";
          createBtn.textContent = '+ Criar e adicionar "' + query + '"';
          createBtn.addEventListener("click", function () {
            createAndAdd(query, createBtn);
          });

          createRow.appendChild(createBtn);
          resultsWrap.appendChild(createRow);
        }
      }
    }

    function fetchResults(query) {
      resultsWrap.innerHTML = '<div class="mf-picker-status">Buscando...</div>';
      const url = searchUrl + "?q=" + encodeURIComponent(query);

      fetch(url, {
        method: "GET",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin",
      })
        .then(function (resp) {
          if (!resp.ok) throw new Error("Erro ao consultar catálogo.");
          return resp.json();
        })
        .then(function (data) {
          renderResults(data.results || [], query);
        })
        .catch(function () {
          resultsWrap.innerHTML =
            '<div class="mf-picker-status">Não foi possível carregar os itens. Tente novamente.</div>';
        });
    }

    function createAndAdd(nome, btnEl) {
      btnEl.disabled = true;
      btnEl.textContent = "Adicionando...";

      const body = new URLSearchParams();
      body.append("nome", nome);

      fetch(createUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
          "X-CSRFToken": getCsrfToken(pickerEl),
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "same-origin",
        body: body.toString(),
      })
        .then(function (resp) {
          if (!resp.ok) throw new Error("Erro ao criar item.");
          return resp.json();
        })
        .then(function (data) {
          if (data.item) {
            addItem(data.item);
            searchInput.value = "";
            fetchResults("");
          }
        })
        .catch(function () {
          btnEl.disabled = false;
          btnEl.textContent = '+ Criar e adicionar "' + nome + '"';
        });
    }

    selectedWrap.addEventListener("click", function (ev) {
      const btn = ev.target.closest("[data-remove-id]");
      if (!btn) return;
      removeItem(btn.dataset.removeId);
    });

    searchInput.addEventListener("input", function () {
      const q = searchInput.value.trim();
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function () {
        fetchResults(q);
      }, 180);
    });

    searchInput.addEventListener("focus", function () {
      if (lastItems.length === 0) {
        fetchResults(searchInput.value.trim());
      }
    });

    // Carrega a lista inicial via AJAX ao abrir a página
    fetchResults("");
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-ajax-picker]").forEach(initPicker);
  });
})();
