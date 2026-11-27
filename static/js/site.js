/* Opexor — interações do site (sem dependências) */
(function () {
  "use strict";
  var doc = document.documentElement;
  var body = document.body;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var store = {
    get: function (k, s) { try { return (s ? sessionStorage : localStorage).getItem(k); } catch (e) { return null; } },
    set: function (k, v, s) { try { (s ? sessionStorage : localStorage).setItem(k, v); } catch (e) {} },
    del: function (k) { try { localStorage.removeItem(k); } catch (e) {} }
  };
  var esc = function (t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };

  /* ---------------------------------------------------------- tema claro/escuro */
  var temaBtn = $("[data-tema]");
  if (temaBtn) {
    temaBtn.addEventListener("click", function () {
      var atual = doc.getAttribute("data-theme") ||
        (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      var novo = atual === "dark" ? "light" : "dark";
      doc.setAttribute("data-theme", novo);
      store.set("opx:tema", novo);
    });
  }

  /* ---------------------------------------------------------- cabeçalho */
  var hdr = $(".hdr");
  if (hdr && hdr.classList.contains("hdr--over")) {
    var onScroll = function () { hdr.classList.toggle("is-stuck", window.scrollY > 40); };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------------------------------------------------------- menu mobile */
  var burger = $(".hdr__burger");
  if (burger) {
    var toggle = function (open) {
      body.classList.toggle("menu-open", open);
      body.classList.toggle("no-scroll", open);
      burger.setAttribute("aria-expanded", open);
      burger.setAttribute("aria-label", open ? "Fechar menu" : "Abrir menu");
    };
    burger.addEventListener("click", function () { toggle(!body.classList.contains("menu-open")); });
    $$(".nav a:not([aria-haspopup])").forEach(function (a) { a.addEventListener("click", function () { toggle(false); }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") toggle(false); });
    var drop = $(".nav__drop > a");
    if (drop) drop.addEventListener("click", function (e) {
      if (window.innerWidth <= 960) { e.preventDefault(); drop.parentNode.classList.toggle("open"); }
    });
  }

  /* ---------------------------------------------------------- animação ao rolar */
  var observar = function (els, fn, opts) {
    if (!("IntersectionObserver" in window) || reduce) { els.forEach(fn); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { fn(en.target); io.unobserve(en.target); } });
    }, opts || { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    els.forEach(function (el) { io.observe(el); });
  };
  observar($$("[data-reveal], .checkcard"), function (el) { el.classList.add("in"); });

  /* trilho do fluxo: acende as etapas em sequência */
  observar($$("[data-rail]"), function (rail) {
    rail.classList.add("in");
    $$("[data-rail-step]", rail).forEach(function (s, i) {
      setTimeout(function () { s.classList.add("on"); }, reduce ? 0 : 250 + i * 380);
    });
  }, { threshold: 0.3 });

  /* ---------------------------------------------------------- contadores */
  var runCount = function (el) {
    var end = parseInt(el.getAttribute("data-count"), 10) || 0;
    if (reduce) { el.textContent = end; return; }
    var t0 = null, dur = 1600;
    var step = function (t) {
      if (!t0) t0 = t;
      var p = Math.min((t - t0) / dur, 1);
      el.textContent = Math.round(end * (1 - Math.pow(1 - p, 4)));
      if (p < 1) requestAnimationFrame(step);
    };
    el.textContent = "0";
    requestAnimationFrame(step);
  };
  observar($$("[data-count]"), runCount, { threshold: 0.5 });

  /* ---------------------------------------------------------- painel animado do hero */
  var tracker = $("[data-tracker]");
  if (tracker) {
    var steps = $$("[data-step]", tracker), bar = $("[data-tracker-bar]", tracker), st = $("[data-tracker-status]", tracker);
    var nomes = ["Recebida", "Em análise", "Proposta enviada", "Em fornecimento"];
    var i = 0;
    var pintar = function () {
      steps.forEach(function (s, k) { s.classList.toggle("done", k < i); s.classList.toggle("atual", k === i); });
      if (bar) bar.style.width = (12 + i * 29) + "%";
      if (st) st.textContent = nomes[i] || "";
    };
    pintar();
    if (!reduce) setInterval(function () { i = (i + 1) % steps.length; pintar(); }, 2600);
  }

  /* ---------------------------------------------------------- toasts */
  $$(".toast").forEach(function (t, k) {
    setTimeout(function () { t.classList.add("out"); setTimeout(function () { t.remove(); }, 450); }, 6000 + k * 400);
  });

  /* ---------------------------------------------------------- copiar */
  $$("[data-copiar]").forEach(function (b) {
    b.addEventListener("click", function () {
      var txt = b.getAttribute("data-copiar");
      var ok = function () { avisar("Copiado: " + txt); };
      if (navigator.clipboard) navigator.clipboard.writeText(txt).then(ok, ok); else ok();
    });
  });

  /* ---------------------------------------------------------- faixa de aviso */
  $$("[data-faixa]").forEach(function (f) {
    var k = "faixa:" + f.getAttribute("data-faixa");
    if (store.get(k, true)) { f.classList.add("is-hidden"); return; }
    var x = $(".faixa__x", f);
    if (x) x.addEventListener("click", function () { f.classList.add("is-hidden"); store.set(k, "1", true); });
  });

  /* ---------------------------------------------------------- modais de aviso */
  var modais = $$("[data-modal]");
  var lastFocus = null;
  var podeAbrir = function (m) {
    var k = "modal:" + m.getAttribute("data-modal"), f = m.getAttribute("data-freq");
    if (f === "sessao") return !store.get(k, true);
    if (f === "uma-vez") return !store.get(k, false);
    return true;
  };
  var marcar = function (m) {
    var k = "modal:" + m.getAttribute("data-modal"), f = m.getAttribute("data-freq");
    if (f === "sessao") store.set(k, "1", true);
    if (f === "uma-vez") store.set(k, "1", false);
  };
  var fila = modais.filter(podeAbrir);
  var abrirProximo = function () {
    var m = fila.shift();
    if (!m) return;
    lastFocus = document.activeElement;
    m.hidden = false; body.classList.add("no-scroll"); marcar(m);
    var x = $(".modal__x", m); if (x) x.focus();
  };
  var fecharModal = function (m) {
    m.classList.add("closing");
    setTimeout(function () {
      m.hidden = true; m.classList.remove("closing"); body.classList.remove("no-scroll");
      if (lastFocus) lastFocus.focus();
      abrirProximo();
    }, 280);
  };
  modais.forEach(function (m) {
    $$("[data-fechar]", m).forEach(function (b) { b.addEventListener("click", function () { fecharModal(m); }); });
    m.addEventListener("keydown", function (e) { if (e.key === "Escape") fecharModal(m); });
  });
  if (fila.length) setTimeout(abrirProximo, 1400);

  /* ==========================================================================
     LISTA DE COTAÇÃO — guardada no navegador, enviada pela página /cotacao/
     ========================================================================== */
  var CHAVE = "opx:lista";
  var lista = (function () { try { return JSON.parse(store.get(CHAVE) || "[]") || []; } catch (e) { return []; } })();
  var salvar = function () { store.set(CHAVE, JSON.stringify(lista)); render(); };
  var gaveta = $("#lista");
  var badge = $("[data-lista-n]");
  var toast = $("[data-added]");
  var toastT = null;

  var avisar = function (msg, comBotao) {
    if (!toast) return;
    toast.innerHTML = "<span>" + esc(msg) + "</span>" + (comBotao ? '<button type="button">Ver lista</button>' : "");
    toast.hidden = false;
    requestAnimationFrame(function () { toast.classList.add("on"); });
    var b = $("button", toast); if (b) b.addEventListener("click", abrirLista);
    clearTimeout(toastT);
    toastT = setTimeout(function () { toast.classList.remove("on"); setTimeout(function () { toast.hidden = true; }, 400); }, 3200);
  };

  var render = function () {
    var n = lista.length;
    if (badge) { badge.hidden = !n; badge.textContent = n; }
    if (!gaveta) return;
    gaveta.classList.toggle("has-itens", n > 0);
    var ul = $("[data-lista-itens]", gaveta);
    ul.innerHTML = lista.map(function (it, k) {
      return '<li><div><strong>' + esc(it.d) + '</strong>' + (it.l ? '<small>' + esc(it.l) + '</small>' : '') +
        '</div><input type="number" min="1" step="1" value="' + (it.q || 1) + '" data-k="' + k + '" aria-label="Quantidade">' +
        '<button type="button" class="icon-btn icon-btn--sm" data-rm="' + k + '" aria-label="Remover"><svg class="ico"><use href="#i-trash"></use></svg></button></li>';
    }).join("");
    $$("[data-add-item]").forEach(function (b) {
      var d = b.getAttribute("data-add-item");
      b.classList.toggle("is-added", lista.some(function (it) { return it.d === d; }));
    });
  };

  var adicionar = function (d, sol, linha) {
    d = (d || "").trim().slice(0, 300);
    if (!d) return;
    var ex = lista.filter(function (it) { return it.d === d; })[0];
    if (ex) ex.q = (ex.q || 1) + 1; else lista.push({ d: d, q: 1, s: sol || "", l: linha || "" });
    salvar();
    avisar("“" + d + "” adicionado à lista", true);
  };

  var abrirLista = function () {
    if (!gaveta) return;
    gaveta.classList.add("is-open"); gaveta.setAttribute("aria-hidden", "false"); body.classList.add("no-scroll");
    var f = $("[data-lista-fechar].icon-btn", gaveta); if (f) f.focus();
  };
  var fecharLista = function () {
    if (!gaveta) return;
    gaveta.classList.remove("is-open"); gaveta.setAttribute("aria-hidden", "true"); body.classList.remove("no-scroll");
  };
  $$("[data-lista-abrir]").forEach(function (b) { b.addEventListener("click", abrirLista); });
  $$("[data-lista-fechar]").forEach(function (b) { b.addEventListener("click", fecharLista); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") fecharLista(); });
  if (gaveta) {
    gaveta.addEventListener("click", function (e) {
      var rm = e.target.closest("[data-rm]");
      if (rm) { lista.splice(+rm.getAttribute("data-rm"), 1); salvar(); }
    });
    gaveta.addEventListener("change", function (e) {
      var k = e.target.getAttribute("data-k");
      if (k !== null) { lista[+k].q = Math.max(1, parseInt(e.target.value, 10) || 1); store.set(CHAVE, JSON.stringify(lista)); }
    });
    var limpar = $("[data-lista-limpar]", gaveta);
    if (limpar) limpar.addEventListener("click", function () { lista = []; salvar(); });
  }
  $$("[data-add-item]").forEach(function (b) {
    b.addEventListener("click", function () {
      adicionar(b.getAttribute("data-add-item"), b.getAttribute("data-add-sol"), b.getAttribute("data-add-linha"));
    });
  });
  $$("[data-add-livre]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var inp = $("input", f);
      adicionar(inp.value, f.getAttribute("data-add-sol"), f.getAttribute("data-add-linha"));
      inp.value = "";
    });
  });
  render();

  /* cotação concluída: esvazia a lista */
  if ($("[data-cotacao-ok]")) { lista = []; store.del(CHAVE); render(); }

  /* ==========================================================================
     FORMULÁRIO DE COTAÇÃO — linhas dinâmicas (formset do Django)
     ========================================================================== */
  var cot = $("[data-cotacao]");
  if (cot) {
    var box = $("[data-itens]", cot), tpl = $("template[data-item-tpl]", cot);
    var total = $("input[name$='-TOTAL_FORMS']", cot);
    var linhas = function () { return $$("[data-item]", box).filter(function (r) { return !r.classList.contains("is-del"); }); };
    var resumo = function () {
      var vis = linhas(), q = 0, n = 0;
      vis.forEach(function (r) {
        var d = $("input[name$='-descricao']", r);
        if (d && d.value.trim()) { n++; q += parseFloat(($("input[name$='-quantidade']", r) || {}).value) || 0; }
      });
      var a = $("[data-resumo-itens]"), b = $("[data-resumo-qtd]");
      if (a) a.textContent = n;
      if (b) b.textContent = Math.round(q * 100) / 100;
    };
    var novaLinha = function (dados) {
      var idx = parseInt(total.value, 10);
      var html = tpl.innerHTML.replace(/__prefix__/g, idx);
      var wrap = document.createElement("div"); wrap.innerHTML = html.trim();
      var row = wrap.firstElementChild;
      box.appendChild(row);
      total.value = idx + 1;
      if (dados) {
        $("input[name$='-descricao']", row).value = dados.d || "";
        $("input[name$='-quantidade']", row).value = dados.q || 1;
        var s = $("input[name$='-solucao']", row); if (s && dados.s) s.value = dados.s;
      }
      return row;
    };
    var vazia = function (r) { var d = $("input[name$='-descricao']", r); return d && !d.value.trim(); };

    /* traz a lista montada nas páginas de soluções (só se o formulário ainda não foi enviado) */
    var temErro = !!$(".field__error, .alert", cot);
    if (lista.length && !temErro) {
      var primeiras = linhas();
      lista.forEach(function (it, k) {
        if (k === 0 && primeiras[0] && vazia(primeiras[0])) {
          var r = primeiras[0];
          $("input[name$='-descricao']", r).value = it.d;
          $("input[name$='-quantidade']", r).value = it.q || 1;
          var s = $("input[name$='-solucao']", r); if (s && it.s) s.value = it.s;
        } else novaLinha(it);
      });
    }
    var addBtn = $("[data-item-add]", cot);
    if (addBtn) addBtn.addEventListener("click", function () {
      var r = novaLinha(); $("input[name$='-descricao']", r).focus(); resumo();
    });
    box.addEventListener("click", function (e) {
      var del = e.target.closest("[data-item-del]");
      if (del) {
        var r = del.closest("[data-item]");
        if (linhas().length === 1) { $$("input:not([type=hidden]):not([type=checkbox])", r).forEach(function (i) { i.value = i.name.match(/quantidade$/) ? 1 : ""; }); resumo(); return; }
        var chk = $("input[name$='-DELETE']", r); if (chk) chk.checked = true;
        r.classList.add("is-del"); resumo(); return;
      }
      var st = e.target.closest("[data-step]");
      if (st) {
        var q = $("input[name$='-quantidade']", st.closest("[data-item]"));
        var v = (parseFloat(q.value) || 0) + parseInt(st.getAttribute("data-step"), 10);
        q.value = Math.max(1, v); resumo();
      }
    });
    box.addEventListener("input", resumo);
    resumo();
  }

  /* ==========================================================================
     MÁSCARAS, CNPJ (numérico e alfanumérico) e consulta automática
     ========================================================================== */
  var mascaraTel = function (v) {
    v = v.replace(/\D/g, "").slice(0, 11);
    if (v.length <= 10) return v.replace(/^(\d{0,2})(\d{0,4})(\d{0,4}).*/, function (_, a, b, c) { return (a ? "(" + a : "") + (a.length === 2 ? ") " : "") + b + (c ? "-" + c : ""); });
    return v.replace(/^(\d{2})(\d{5})(\d{0,4}).*/, "($1) $2-$3");
  };
  var limparCnpj = function (v) { return v.toUpperCase().replace(/[^0-9A-Z]/g, "").slice(0, 14); };
  var mascaraCnpj = function (v) {
    var c = limparCnpj(v), o = "";
    for (var k = 0; k < c.length; k++) { if (k === 2 || k === 5) o += "."; if (k === 8) o += "/"; if (k === 12) o += "-"; o += c[k]; }
    return o;
  };
  var cnpjValido = function (v) {
    var c = limparCnpj(v);
    if (!/^[0-9A-Z]{12}\d{2}$/.test(c) || /^(.)\1+$/.test(c)) return false;
    var dv = function (base, pesos) {
      var s = 0; for (var k = 0; k < pesos.length; k++) s += (base.charCodeAt(k) - 48) * pesos[k];
      var r = s % 11; return r < 2 ? 0 : 11 - r;
    };
    var p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], p2 = [6].concat(p1);
    var d1 = dv(c.slice(0, 12), p1), d2 = dv(c.slice(0, 12) + d1, p2);
    return c.slice(12) === "" + d1 + d2;
  };
  $$("[data-mask=tel]").forEach(function (i) { i.addEventListener("input", function () { i.value = mascaraTel(i.value); }); });
  $$("[data-mask=cnpj]").forEach(function (i) {
    var form = i.closest("form");
    var status = form && $("[data-cnpj-status]", form);
    var ultimo = "";
    var info = function (cls, txt) { if (!status) return; status.hidden = !txt; status.className = "cnpj-status " + cls; status.textContent = txt; };
    i.addEventListener("input", function () {
      i.value = mascaraCnpj(i.value);
      var c = limparCnpj(i.value);
      i.classList.remove("is-ok", "is-bad");
      if (c.length < 14) { info("", ""); return; }
      if (!cnpjValido(c)) { i.classList.add("is-bad"); info("err", "CNPJ inválido — confira os números."); return; }
      i.classList.add("is-ok");
      if (c === ultimo || !/^\d{14}$/.test(c) || !window.fetch) { info("ok", "CNPJ válido."); return; }
      ultimo = c;
      info("", "Consultando dados públicos do CNPJ…");
      fetch("https://brasilapi.com.br/api/cnpj/v1/" + c).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
        if (!d) { info("ok", "CNPJ válido."); return; }
        var preencher = function (k, v) { var el = $("[data-cnpj-fill=" + k + "]", form); if (el && !el.value && v) el.value = v; };
        preencher("razao", d.razao_social);
        preencher("cidade", d.municipio ? d.municipio.charAt(0) + d.municipio.slice(1).toLowerCase() : "");
        preencher("uf", d.uf);
        info("ok", "CNPJ válido" + (d.descricao_situacao_cadastral ? " · situação: " + d.descricao_situacao_cadastral.toLowerCase() : "") + ". Dados preenchidos automaticamente.");
      }).catch(function () { info("ok", "CNPJ válido."); });
    });
  });

  /* ---------------------------------------------------------- busca nas soluções */
  var busca = $("[data-busca-input]");
  if (busca) {
    var norm = function (t) { return t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); };
    var cards = $$("[data-busca-grid] [data-busca]"), vazio = $("[data-busca-vazio]"), infoB = $("[data-busca-info]");
    busca.addEventListener("input", function () {
      var q = norm(busca.value.trim()), vis = 0;
      cards.forEach(function (c) { var ok = !q || norm(c.getAttribute("data-busca")).indexOf(q) > -1; c.classList.toggle("is-filtered", !ok); if (ok) vis++; });
      if (vazio) vazio.hidden = vis > 0;
      if (infoB) infoB.textContent = q ? vis + " linha" + (vis === 1 ? "" : "s") + " encontrada" + (vis === 1 ? "" : "s") : "";
    });
  }

  /* ---------------------------------------------------------- filtro de vagas por área */
  $$("[data-filtro-area]").forEach(function (b) {
    b.addEventListener("click", function () {
      $$("[data-filtro-area]").forEach(function (o) { o.classList.remove("on"); });
      b.classList.add("on");
      var a = b.getAttribute("data-filtro-area");
      $$(".vcard[data-area]").forEach(function (c) { c.classList.toggle("is-filtered", !!a && c.getAttribute("data-area") !== a); });
    });
  });

  /* ---------------------------------------------------------- upload (arrastar e soltar) */
  $$("[data-drop]").forEach(function (d) {
    var input = $("input[type=file]", d), txt = $(".drop__txt", d);
    if (!input || !txt) return;
    var orig = txt.innerHTML;
    input.addEventListener("change", function () {
      var f = input.files && input.files[0];
      d.classList.toggle("has-file", !!f);
      txt.innerHTML = f ? "<b>" + esc(f.name) + "</b><br>" + Math.round(f.size / 1024) + " KB · clique para trocar" : orig;
    });
    ["dragenter", "dragover"].forEach(function (ev) { d.addEventListener(ev, function () { d.classList.add("is-over"); }); });
    ["dragleave", "drop"].forEach(function (ev) { d.addEventListener(ev, function () { d.classList.remove("is-over"); }); });
  });

  /* ---------------------------------------------------------- relato anônimo */
  var anon = $("input[name=anonima]"), ident = $("[data-identificacao]");
  if (anon && ident) { var upd = function () { ident.hidden = anon.checked; }; anon.addEventListener("change", upd); upd(); }

  /* ---------------------------------------------------------- envio: evita clique duplo */
  $$("[data-form]").forEach(function (f) {
    f.addEventListener("submit", function () {
      var b = $("button[type=submit]", f);
      if (b) setTimeout(function () { b.disabled = true; b.firstChild.textContent = "Enviando… "; }, 0);
    });
  });
})();
