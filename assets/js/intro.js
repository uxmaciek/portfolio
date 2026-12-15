/* Wejście strony: tekst główny i blok kontaktowy piszą się litera po literze (jak w przykładzie),
   z migającym kursorem; w tym samym czasie karuzela wjeżdża na ekran (CSS .intro). */
(() => {
  const root = document.documentElement;
  if (!root.classList.contains("js-intro")) return;           // ograniczony ruch: wszystko od razu

  // owiń każdą literę w <span class="tw"> (układ i justowanie są od początku ostateczne)
  function wrap(el) {
    const chars = [];
    const walk = (node) => {
      for (const n of [...node.childNodes]) {
        if (n.nodeType === 3) {
          const txt = n.textContent;
          if (!txt.trim() && /\n/.test(txt)) continue;          // same wcięcia w HTML
          const frag = document.createDocumentFragment();
          for (const ch of txt.replace(/\s+/g, " ")) {
            const s = document.createElement("span"); s.className = "tw"; s.textContent = ch;
            frag.appendChild(s); chars.push(s);
          }
          n.replaceWith(frag);
        } else if (n.nodeType === 1) walk(n);
      }
    };
    walk(el);
    return chars;
  }
  const lead = document.getElementById("lead");
  const contact = document.querySelector(".contact");
  lead.setAttribute("aria-label", lead.textContent.replace(/\s+/g, " ").trim());
  const A = wrap(lead), B = wrap(contact);
  root.classList.add("typing");
  root.classList.remove("js-intro");

  // pisanie jak człowiek: słowa zrywami, przerwy między wyrazami, czasem zawahanie,
  // dłuższe pauzy po interpunkcji; całość skalowana do zadanego czasu
  function plan(chars, totalMs) {
    const d = chars.map((c, i) => {
      const ch = c.textContent, nx = chars[i + 1] ? chars[i + 1].textContent : "";
      let v = 0.45 + Math.random() * 0.9;                       // litera w słowie
      if (ch === " ") v = 1.2 + Math.random() * 2.2;             // przerwa między wyrazami
      if (/[,;:]/.test(ch)) v = 5 + Math.random() * 4;
      if (/[.!?]/.test(ch)) v = 8 + Math.random() * 5;
      if (ch === " " && Math.random() < 0.12) v += 4 + Math.random() * 6;   // zawahanie przed słowem
      if (nx === " " && Math.random() < 0.25) v *= 0.6;          // szybkie domknięcie słowa
      return v;
    });
    const sum = d.reduce((a, b) => a + b, 0);
    return d.map((v) => v * totalMs / sum);
  }
  function type(chars, startMs, totalMs) {
    const delays = plan(chars, totalMs);
    let i = 0, prev = null;
    chars[0].classList.add("cur0");
    const step = () => {
      if (prev) prev.classList.remove("cur");
      chars[0].classList.remove("cur0");
      const c = chars[i]; c.classList.add("on", "cur"); prev = c;
      if (i === chars.length - 1) { c.classList.add("done"); return; }
      setTimeout(step, delays[i++]);
    };
    setTimeout(step, startMs);
  }
  type(A, 700, 6900);                       // tekst główny ~6,9 s (o 50% wolniej niż 4,6 s)
  type(B, 700, 4200);                       // kontakt w tym samym czasie

  // po zakończeniu: zdejmij klasy wejścia (karuzela działa dalej normalnie)
  setTimeout(() => { root.classList.remove("intro"); }, 6000);
})();
