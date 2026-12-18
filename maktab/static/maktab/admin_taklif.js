/* Qidiruv maydoniga yozganda pastda takliflar chiqadi (Google'dagidek).
   - har harfdan keyin 180 ms kutib so'rov yuboradi (har tugmaga emas);
   - ↑ ↓ bilan tanlash, Enter — tanlangan o'quvchini ochish, Esc — yopish;
   - oxirgi qator: oddiy qidiruv ("hammasini qidirish").
   Natijalar textContent orqali chiziladi: ismdagi belgi HTML bo'lib ishlamaydi. */
(function () {
  "use strict";
  var kirish = document.getElementById("searchbar");
  var sozlama = document.getElementById("taklif-sozlama");
  if (!kirish || !sozlama) return;

  var manzil = sozlama.dataset.url;
  var royxat = document.createElement("ul");
  royxat.id = "taklif-royxat";
  royxat.className = "taklif";
  royxat.setAttribute("role", "listbox");
  royxat.hidden = true;
  kirish.insertAdjacentElement("afterend", royxat);
  kirish.parentElement.classList.add("taklif-joyi");

  kirish.setAttribute("autocomplete", "off");
  kirish.setAttribute("role", "combobox");
  kirish.setAttribute("aria-autocomplete", "list");
  kirish.setAttribute("aria-controls", royxat.id);
  kirish.setAttribute("aria-expanded", "false");
  kirish.setAttribute("placeholder", "Familiya yoki ism yozing…");

  var tanlangan = -1, oxirgiSorov = 0, taymer = null;

  // yangi alifbo -> eski: "Şa" yozilsa "Sha" ni ajratib ko'rsatish uchun
  var ESKI = { "ş": "sh", "Ş": "Sh", "ç": "ch", "Ç": "Ch", "ğ": "g'", "Ğ": "G'", "ō": "o'", "Ō": "O'" };
  function eski(m) { return m.replace(/[şŞçÇğĞōŌ]/g, function (h) { return ESKI[h]; }); }

  function qatorlar() { return royxat.querySelectorAll("li"); }

  function yop() {
    royxat.hidden = true;
    kirish.setAttribute("aria-expanded", "false");
    tanlangan = -1;
  }

  function belgila(i) {
    var q = qatorlar();
    if (!q.length) return;
    tanlangan = (i + q.length) % q.length;
    q.forEach(function (li, j) { li.classList.toggle("faol", j === tanlangan); li.setAttribute("aria-selected", j === tanlangan); });
    kirish.setAttribute("aria-activedescendant", q[tanlangan].id);
  }

  // so'rovdagi so'zlarni ism ichida <mark> bilan ajratadi (DOM orqali, xavfsiz)
  function ajrat(matn, sozlar, ota) {
    var kichik = matn.toLowerCase(), i = 0, joylar = [];
    sozlar.forEach(function (s) {
      var k = kichik.indexOf(s);
      if (k >= 0) joylar.push([k, k + s.length]);
    });
    joylar.sort(function (a, b) { return a[0] - b[0]; });
    joylar.forEach(function (j) {
      if (j[0] < i) return;
      ota.appendChild(document.createTextNode(matn.slice(i, j[0])));
      var m = document.createElement("mark");
      m.textContent = matn.slice(j[0], j[1]);
      ota.appendChild(m);
      i = j[1];
    });
    ota.appendChild(document.createTextNode(matn.slice(i)));
  }

  function chiz(natijalar, sorov) {
    royxat.textContent = "";
    var sozlar = eski(sorov).toLowerCase().split(/\s+/).filter(Boolean);
    natijalar.forEach(function (n, i) {
      var li = document.createElement("li");
      li.id = "taklif-" + i;
      li.setAttribute("role", "option");
      var a = document.createElement("a");
      a.href = n.url;
      var ism = document.createElement("span");
      ism.className = "taklif-ism";
      ajrat(n.fish, sozlar, ism);
      var sinf = document.createElement("span");
      sinf.className = "taklif-sinf";
      sinf.textContent = n.sinf + (n.faol ? "" : " (ketgan)");
      a.appendChild(ism);
      a.appendChild(sinf);
      li.appendChild(a);
      royxat.appendChild(li);
    });
    var hamma = document.createElement("li");
    hamma.id = "taklif-hammasi";
    hamma.setAttribute("role", "option");
    hamma.className = "taklif-hammasi";
    var b = document.createElement("a");
    b.href = "#";
    b.textContent = natijalar.length ? "«" + sorov + "» bōyiça hammasini qidiriş" : "Hech kim topilmadi. «" + sorov + "» bōyiça qidiriş";
    b.addEventListener("mousedown", function (e) { e.preventDefault(); kirish.form.submit(); });
    hamma.appendChild(b);
    royxat.appendChild(hamma);
    royxat.hidden = false;
    kirish.setAttribute("aria-expanded", "true");
    tanlangan = -1;
  }

  function izla() {
    var sorov = kirish.value.trim();
    if (!sorov) { yop(); return; }
    var raqam = ++oxirgiSorov;
    fetch(manzil + "?q=" + encodeURIComponent(sorov), { credentials: "same-origin" })
      .then(function (j) { return j.ok ? j.json() : { natijalar: [] }; })
      .then(function (d) { if (raqam === oxirgiSorov && kirish.value.trim() === sorov) chiz(d.natijalar, sorov); })
      .catch(function () { /* internet uzilsa: takliflarsiz, oddiy qidiruv ishlayveradi */ });
  }

  kirish.addEventListener("input", function () {
    clearTimeout(taymer);
    taymer = setTimeout(izla, 180);
  });
  kirish.addEventListener("focus", function () { if (kirish.value.trim()) izla(); });
  kirish.addEventListener("blur", function () { setTimeout(yop, 150); });
  kirish.addEventListener("keydown", function (e) {
    if (royxat.hidden) return;
    if (e.key === "ArrowDown") { e.preventDefault(); belgila(tanlangan + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); belgila(tanlangan - 1); }
    else if (e.key === "Escape") { yop(); }
    else if (e.key === "Enter" && tanlangan >= 0) {
      var li = qatorlar()[tanlangan];
      e.preventDefault();
      if (li.classList.contains("taklif-hammasi")) kirish.form.submit();
      else window.location.href = li.querySelector("a").href;
    }
  });
  // taklifni bosishda maydon fokusni yo'qotib ro'yxat yopilmasin
  royxat.addEventListener("mousedown", function (e) { e.preventDefault(); });
  royxat.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (a && a.getAttribute("href") !== "#") window.location.href = a.href;
  });
})();
