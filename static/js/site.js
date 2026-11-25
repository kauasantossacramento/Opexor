/* Opexor — interações do site (sem dependências) */
(function () {
  "use strict";
  var doc = document.documentElement;
  var body = document.body;
  doc.classList.remove("no-js");
  doc.classList.add("js");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var store = {
    get: function (k, s) { try { return (s ? sessionStorage : localStorage).getItem(k); } catch (e) { return null; } },
    set: function (k, v, s) { try { (s ? sessionStorage : localStorage).setItem(k, v); } catch (e) {} }
  };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };
  var semAcento = function (t) { return (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim(); };

  /* ---------------------------------------------------------- cabeçalho */
  var hdr = document.querySelector(".topo");
  if (hdr) {
    var onScroll = function () { hdr.classList.toggle("is-stuck", window.scrollY > 10); };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------------------------------------------------------- menu mobile e mega menu */
  var burger = document.querySelector(".topo__burger");
  var toggleMenu = function (open) {
    body.classList.toggle("menu-open", open);
    body.classList.toggle("no-scroll", open);
    if (burger) {
      burger.setAttribute("aria-expanded", open);
      burger.setAttribute("aria-label", open ? "Fechar menu" : "Abrir menu");
    }
  };
  if (burger) burger.addEventListener("click", function () { toggleMenu(!body.classList.contains("menu-open")); });
  $$(".menu__drop").forEach(function (d) {
    var b = d.querySelector("button");
    b.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = !d.classList.contains("open");
      d.classList.toggle("open", open);
      b.setAttribute("aria-expanded", open);
    });
  });
  document.addEventListener("click", function (e) {
    $$(".menu__drop.open").forEach(function (d) {
      if (!d.contains(e.target)) { d.classList.remove("open"); d.querySelector("button").setAttribute("aria-expanded", "false"); }
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      toggleMenu(false);
      $$(".menu__drop.open").forEach(function (d) { d.classList.remove("open"); });
    }
  });

  /* ---------------------------------------------------------- animação ao rolar */
  var reveals = $$("[data-reveal]");
  if ("IntersectionObserver" in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("in"); });
  }

  /* ---------------------------------------------------------- painel de fluxo do herói */
  var fluxo = document.querySelector("[data-fluxo]");
  if (fluxo) {
    var etapas = $$(".fluxo-trilha li", fluxo), itens = $$(".fluxo-itens li", fluxo);
    var trilha = fluxo.querySelector(".fluxo-trilha"), barra = fluxo.querySelector("[data-fluxo-barra]");
    var status = fluxo.querySelector("[data-fluxo-status]");
    var passo = 0;
    var desenhar = function () {
      etapas.forEach(function (e, i) { e.classList.toggle("on", i === passo); e.classList.toggle("feito", i < passo); });
      itens.forEach(function (it, i) { it.classList.toggle("ok", passo === etapas.length - 1 || i < passo); });
      trilha.style.setProperty("--prog", passo / (etapas.length - 1));
      barra.style.width = ((passo + 1) / etapas.length * 100) + "%";
      status.textContent = etapas[passo].getAttribute("data-passo");
    };
    if (reduce) { passo = etapas.length - 1; desenhar(); }
    else {
      desenhar();
      setInterval(function () { passo = (passo + 1) % etapas.length; desenhar(); }, 2600);
    }
  }

  /* ---------------------------------------------------------- contagem regressiva */
  $$("[data-contagem]").forEach(function (el) {
    var alvo = new Date(el.getAttribute("data-contagem")).getTime();
    var campos = { d: el.querySelector("[data-d]"), h: el.querySelector("[data-h]"), m: el.querySelector("[data-m]"), s: el.querySelector("[data-s]") };
    var pad = function (n) { return n < 10 ? "0" + n : "" + n; };
    var tick = function () {
      var diff = Math.max(0, alvo - Date.now());
      var s = Math.floor(diff / 1000);
      campos.d.textContent = Math.floor(s / 86400);
      campos.h.textContent = pad(Math.floor(s % 86400 / 3600));
      campos.m.textContent = pad(Math.floor(s % 3600 / 60));
      campos.s.textContent = pad(s % 60);
      if (diff <= 0) clearInterval(timer);
    };
    var timer = setInterval(tick, 1000);
    tick();
  });

  /* ---------------------------------------------------------- toasts */
  $$(".toast").forEach(function (t, i) {
    setTimeout(function () { t.classList.add("sai"); setTimeout(function () { t.remove(); }, 450); }, 6500 + i * 400);
  });

  /* ---------------------------------------------------------- faixa de aviso */
  $$("[data-faixa]").forEach(function (f) {
    var k = "faixa:" + f.getAttribute("data-faixa");
    if (store.get(k, true)) { f.classList.add("is-hidden"); return; }
    var x = f.querySelector(".faixa__x");
    if (x) x.addEventListener("click", function () { f.classList.add("is-hidden"); store.set(k, "1", true); });
  });

  /* ---------------------------------------------------------- modais de aviso */
  var modais = $$("[data-modal]");
  var ultimoFoco = null;
  var fila = [];
  var abrirProximo = function () {
    var m = fila.shift();
    if (!m) return;
    ultimoFoco = document.activeElement;
    m.hidden = false; body.classList.add("no-scroll");
    var k = "modal:" + m.getAttribute("data-modal"), f = m.getAttribute("data-freq");
    if (f === "sessao") store.set(k, "1", true);
    if (f === "uma-vez") store.set(k, "1", false);
    var x = m.querySelector(".modal__x"); if (x) x.focus();
  };
  var fechar = function (m) {
    m.classList.add("fechando");
    setTimeout(function () {
      m.hidden = true; m.classList.remove("fechando"); body.classList.remove("no-scroll");
      if (ultimoFoco) ultimoFoco.focus();
      abrirProximo();
    }, 280);
  };
  modais.forEach(function (m) {
    $$("[data-fechar]", m).forEach(function (b) { b.addEventListener("click", function () { fechar(m); }); });
    m.addEventListener("keydown", function (e) { if (e.key === "Escape") fechar(m); });
    var k = "modal:" + m.getAttribute("data-modal"), f = m.getAttribute("data-freq");
    var pode = f === "sessao" ? !store.get(k, true) : f === "uma-vez" ? !store.get(k, false) : true;
    if (pode) fila.push(m);
  });
  if (fila.length) setTimeout(abrirProximo, 1600);

  /* ---------------------------------------------------------- aviso de cookies */
  var ck = document.querySelector("[data-cookies]");
  if (ck && !store.get("cookies-ok")) {
    ck.hidden = false;
    ck.querySelector("button").addEventListener("click", function () { ck.hidden = true; store.set("cookies-ok", "1"); });
  }

  /* ---------------------------------------------------------- filtro de demandas (fornecedores) */
  $$("[data-filtro-linha]").forEach(function (b) {
    b.addEventListener("click", function () {
      $$("[data-filtro-linha]").forEach(function (o) { o.classList.toggle("on", false); o.setAttribute("aria-pressed", "false"); });
      b.classList.add("on"); b.setAttribute("aria-pressed", "true");
      var l = b.getAttribute("data-filtro-linha");
      $$(".dcard[data-linha]").forEach(function (c) { c.classList.toggle("is-filtrado", !!l && c.getAttribute("data-linha") !== l); });
    });
  });

  /* ---------------------------------------------------------- quantidade (+ / −) */
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-qtd]") : null;
    if (!b) return;
    var input = b.parentNode.querySelector("input");
    var v = (parseInt(input.value, 10) || 1) + parseInt(b.getAttribute("data-qtd"), 10);
    input.value = Math.max(1, Math.min(999999, v));
    input.dispatchEvent(new Event("change", { bubbles: true }));
  });

  /* ---------------------------------------------------------- adicionar à lista de cotação */
  var avisoLista = document.querySelector("[data-aviso-lista]");
  var avisoTimer = null;
  var atualizarTotal = function (n) {
    $$("[data-lista-total]").forEach(function (el) { el.textContent = n; el.hidden = !n; });
    $$("[data-lista-total-txt]").forEach(function (el) { el.textContent = n; });
    var link = document.querySelector("[data-lista-link]");
    if (link) {
      link.setAttribute("aria-label", "Minha lista de cotação: " + n + " itens");
      link.classList.toggle("pula", false); void link.offsetWidth; link.classList.add("pula");
    }
  };
  $$("[data-add]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!window.fetch || !window.FormData) return;
      e.preventDefault();
      var btn = form.querySelector(".add__btn"), txt = form.querySelector(".add__txt");
      btn.disabled = true;
      fetch(form.action, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" }, credentials: "same-origin" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (d) {
          atualizarTotal(d.total);
          btn.classList.add("is-na-lista", "ok");
          txt.textContent = "Na lista ✓";
          setTimeout(function () { btn.classList.toggle("ok", false); txt.textContent = "Somar à lista"; }, 1800);
          if (avisoLista) {
            avisoLista.querySelector("[data-aviso-lista-txt]").textContent = "“" + d.nome + "” está na sua lista.";
            avisoLista.hidden = false;
            requestAnimationFrame(function () { avisoLista.classList.add("on"); });
            clearTimeout(avisoTimer);
            avisoTimer = setTimeout(function () {
              avisoLista.classList.toggle("on", false);
              setTimeout(function () { avisoLista.hidden = true; }, 400);
            }, 4200);
          }
        })
        .catch(function () { form.submit(); })
        .then(function () { btn.disabled = false; });
    });
  });

  /* ---------------------------------------------------------- máscara de CNPJ */
  $$("[data-cnpj]").forEach(function (input) {
    input.addEventListener("input", function () {
      var d = input.value.replace(/\D/g, "").slice(0, 14), out = d;
      if (d.length > 12) out = d.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{0,2})$/, "$1.$2.$3/$4-$5");
      else if (d.length > 8) out = d.replace(/^(\d{2})(\d{3})(\d{3})(\d{0,4})$/, "$1.$2.$3/$4");
      else if (d.length > 5) out = d.replace(/^(\d{2})(\d{3})(\d{0,3})$/, "$1.$2.$3");
      else if (d.length > 2) out = d.replace(/^(\d{2})(\d{0,3})$/, "$1.$2");
      input.value = out;
    });
  });

  /* ---------------------------------------------------------- assistente de cotação (3 passos) */
  $$("[data-wizard]").forEach(function (form) {
    var passos = $$(".passo", form);
    var marcas = $$(".passos li", form);
    var voltar = form.querySelector("[data-voltar]");
    var avancar = form.querySelector("[data-avancar]");
    var enviar = form.querySelector("[data-enviar]");
    var resumo = form.querySelector("[data-resumo]");
    var atual = 0;
    passos.forEach(function (p, i) { if (atual === 0 && p.querySelector(".campo--erro")) atual = i; });
    var esc = function (t) { var d = document.createElement("div"); d.textContent = t; return d.innerHTML; };
    var valido = function (p) {
      var ok = true;
      $$("input, select, textarea", p).forEach(function (el) {
        if (el.type === "radio" && el.required) {
          if (!p.querySelector("input[name='" + el.name + "']:checked")) ok = false;
        } else if (!el.checkValidity()) ok = false;
      });
      if (!ok) {
        var primeiro = p.querySelector(":invalid") || p.querySelector("input[type=radio]");
        if (primeiro && primeiro.reportValidity) primeiro.reportValidity();
        return false;
      }
      // passo 1: precisa de ao menos um item da lista, uma descrição ou uma linha marcada
      if (p === passos[0]) {
        var temLista = p.querySelectorAll(".lista-cot li").length > 0;
        var livres = form.querySelector("[name=itens_livres]");
        var linhas = p.querySelectorAll("[name=linhas]:checked").length > 0;
        if (!temLista && !linhas && livres && !livres.value.trim()) {
          livres.setCustomValidity("Descreva os itens, escolha uma linha ou adicione produtos do catálogo.");
          livres.reportValidity();
          livres.addEventListener("input", function () { livres.setCustomValidity(""); }, { once: true });
          return false;
        }
      }
      return true;
    };
    var montarResumo = function () {
      if (!resumo) return;
      var v = function (n) { var el = form.querySelector("[name='" + n + "']"); return el ? el.value.trim() : ""; };
      var marcado = function (n) { var el = form.querySelector("[name=" + n + "]:checked"); return el ? el.parentNode.textContent.trim() : ""; };
      var nItens = form.querySelectorAll(".lista-cot li").length;
      var livres = v("itens_livres").split("\n").filter(function (l) { return l.trim(); }).length;
      var partes = [];
      if (nItens) partes.push(nItens + " item(ns) do catálogo");
      if (livres) partes.push(livres + " item(ns) descrito(s)");
      resumo.innerHTML = "<b>" + esc(v("organizacao")) + "</b>" + (v("cnpj") ? " · " + esc(v("cnpj")) : "") +
        " · " + esc(v("cidade")) + "/" + esc(v("uf")) + "<br>" + esc(partes.join(" + ") || "Linhas de interesse") +
        " · " + esc(marcado("modalidade")) + " · " + esc(marcado("prazo"));
    };
    var mostrar = function (i) {
      atual = i;
      passos.forEach(function (p, n) { p.hidden = n !== i; });
      marcas.forEach(function (m, n) { m.classList.toggle("on", n === i); m.classList.toggle("feito", n < i); });
      voltar.hidden = i === 0;
      avancar.hidden = i === passos.length - 1;
      enviar.hidden = i !== passos.length - 1;
      if (i === passos.length - 1) montarResumo();
    };
    avancar.addEventListener("click", function () {
      if (valido(passos[atual])) { mostrar(atual + 1); form.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" }); }
    });
    voltar.addEventListener("click", function () { mostrar(atual - 1); });
    form.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && e.target.tagName === "INPUT" && atual < passos.length - 1) { e.preventDefault(); avancar.click(); }
    });
    mostrar(atual);
  });

  /* ---------------------------------------------------------- upload de arquivo */
  $$("[data-drop]").forEach(function (d) {
    var input = d.querySelector("input[type=file]"), txt = d.querySelector(".drop__txt");
    var orig = txt.innerHTML;
    input.addEventListener("change", function () {
      var f = input.files && input.files[0];
      d.classList.toggle("has-file", !!f);
      if (f) { txt.textContent = ""; var b = document.createElement("b"); b.textContent = f.name; txt.appendChild(b); txt.appendChild(document.createTextNode(" (" + Math.round(f.size / 1024) + " KB)")); }
      else txt.innerHTML = orig;
    });
    ["dragenter", "dragover"].forEach(function (ev) { d.addEventListener(ev, function () { d.classList.add("is-over"); }); });
    ["dragleave", "drop"].forEach(function (ev) { d.addEventListener(ev, function () { d.classList.remove("is-over"); }); });
  });

  /* ---------------------------------------------------------- relato anônimo */
  var anon = document.querySelector("input[name=anonima]");
  var ident = document.querySelector("[data-identificacao]");
  if (anon && ident) {
    var upd = function () { ident.hidden = anon.checked; };
    anon.addEventListener("change", upd); upd();
  }

  /* ---------------------------------------------------------- envio: evita clique duplo */
  $$("[data-form]").forEach(function (f) {
    f.addEventListener("submit", function () {
      var b = f.querySelector("button[type=submit]:not([hidden])");
      if (b) { setTimeout(function () { b.disabled = true; }, 0); b.style.opacity = ".7"; b.firstChild.textContent = "Enviando… "; }
    });
  });

  /* ---------------------------------------------------------- galeria (lightbox) */
  $$("[data-lightbox]").forEach(function (b) {
    b.addEventListener("click", function () {
      var lb = document.createElement("div");
      lb.className = "lightbox"; lb.setAttribute("role", "dialog"); lb.setAttribute("aria-label", "Foto ampliada");
      var img = document.createElement("img"); img.src = b.getAttribute("data-lightbox"); img.alt = b.getAttribute("aria-label") || "";
      lb.appendChild(img);
      var fecha = function () { lb.remove(); body.classList.remove("no-scroll"); document.removeEventListener("keydown", esc); };
      var esc = function (e) { if (e.key === "Escape") fecha(); };
      lb.addEventListener("click", fecha); document.addEventListener("keydown", esc);
      body.appendChild(lb); body.classList.add("no-scroll");
    });
  });
})();
