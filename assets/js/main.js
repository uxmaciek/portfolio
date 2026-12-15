(() => {
  const stage = document.getElementById("stage");
  const work = stage.querySelector(".work");
  const list = document.getElementById("list");
  const next = document.getElementById("next");
  const projects = window.PROJECTS || [];
  const mobileMQ = matchMedia("(max-width: 900px)");
  const reduceMQ = matchMedia("(prefers-reduced-motion: reduce)");

  const isMobile = () => mobileMQ.matches;
  const unit = () => Math.min(innerWidth / 1920, innerHeight / 1000);
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // Prędkość przewijania (px/s): desktop w jednostkach makiety, mobile w px
  const SPEED_DESKTOP = 40;   // × --u
  const SPEED_MOBILE = 32;
  const MOBILE_PAUSE = 4000;  // ms zatrzymania po stuknięciu (karta bez animacji)
  const MOBILE_PAUSE_VIDEO = 12000; // karta z animacją: jedna pełna pętla
  const TOP = 2;              // górny margines kolumny w makiecie

  // ---------- Karty (dwa komplety → płynna pętla) ----------
  // telefon: pionowe wersje okładek (covers/<slug>-m.webp / -m.mp4 / -m-av1.mp4)
  const media = (p) => {
    if (isMobile() && p.m) return { poster: p.m + ".webp", video: p.video ? { mp4: p.m + ".mp4", av1: p.m + "-av1.mp4" } : null };
    return { poster: p.poster, video: p.video };
  };
  const cardHTML = (p, i, clone) => `
    <a class="card" href="${esc(p.url)}" target="_blank" rel="noopener" style="--i:${Math.min(i, 5)}" data-p="${i}"
       ${clone ? 'aria-hidden="true" tabindex="-1"' : ""} aria-label="${esc(p.title)} — ${esc(p.role)}">
      <div class="card__media">
        ${media(p).poster
          ? `<img src="${esc(media(p).poster)}" alt="" loading="${i < 3 && !clone ? "eager" : "lazy"}" decoding="async">`
          : `<span class="card__ph" aria-hidden="true">${esc(p.title)}</span>`}
      </div>
      <div class="card__cap">
        <span class="card__info"><span class="card__title">${esc(p.title)}</span><span class="card__role">${esc(p.role)}</span></span>
        <span class="card__go">[ Klik ]</span>
      </div>
    </a>`;
  const render = () => {
    list.innerHTML = projects.map((p, i) => cardHTML(p, i, false)).join("") +
                     projects.map((p, i) => cardHTML(p, i, true)).join("");
  };
  render();

  // ---------- Wideo: pobierane i grane dopiero na aktywnej karcie ----------
  function videoFor(card) {
    const box = card.querySelector(".card__media");
    let el = box.querySelector("video");
    if (el) return el;
    const v = media(projects[+card.dataset.p]).video;
    if (!v || reduceMQ.matches) return null;
    el = document.createElement("video");
    el.muted = true; el.loop = true; el.playsInline = true;
    el.setAttribute("muted", ""); el.setAttribute("playsinline", "");
    el.preload = "auto";
    if (v.av1) el.insertAdjacentHTML("beforeend", `<source src="${esc(v.av1)}" type='video/mp4; codecs="av01.0.08M.08"'>`);
    el.insertAdjacentHTML("beforeend", `<source src="${esc(v.mp4)}" type="video/mp4">`);
    el.querySelector("source:last-child").addEventListener("error", () => el.remove());
    el.addEventListener("playing", () => box.classList.add("is-playing"));
    box.appendChild(el);
    return el;
  }
  function startVideo(card) {
    const el = videoFor(card);
    if (!el) return;
    clearTimeout(el._reset);
    el.play().catch(() => {});
  }
  function stopVideo(card) {
    const box = card.querySelector(".card__media");
    const el = box.querySelector("video");
    if (!el) return;
    el.pause();
    box.classList.remove("is-playing");                          // wraca statyczna okładka
    el._reset = setTimeout(() => { try { el.currentTime = 0; } catch (e) {} }, 400);
  }

  // ---------- Aktywna karta (podpis + zatrzymanie + animacja) ----------
  let active = null, resumeTimer = 0;
  function setActive(card) {
    if (active === card) return;
    if (active) { active.classList.remove("is-active"); stopVideo(active); }
    active = card;
    if (active) { active.classList.add("is-active"); startVideo(active); }
  }
  // desktop: najechanie kursorem / fokus z klawiatury
  // odstęp między kartami nie gasi podpisu: aktywna karta zmienia się dopiero po najechaniu na inną kartę
  list.addEventListener("pointerover", (e) => { if (e.pointerType !== "mouse") return; const c = e.target.closest(".card"); if (c) setActive(c); });
  list.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") setActive(null); });
  list.addEventListener("focusin", (e) => { if (!isMobile() && e.target.matches(":focus-visible")) setActive(e.target.closest(".card")); });
  list.addEventListener("focusout", () => { if (!isMobile()) setActive(null); });

  // ---------- Ruch ----------
  const INTRO = document.documentElement.classList.contains("intro");   // wejście strony: start poza ekranem
  let offset = INTRO ? -innerHeight : 0, vel = 0, run = 1, last = performance.now();

  function setSize() {
    // wysokość/szerokość jednego kompletu (połowa listy)
    const half = list.children[projects.length];
    if (!half) return 0;
    return isMobile() ? half.offsetLeft - list.firstElementChild.offsetLeft
                      : half.offsetTop - list.firstElementChild.offsetTop;
  }

  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const mob = isMobile();
    if (mob) { mobileFrame(dt); requestAnimationFrame(frame); return; }
    const u = unit();
    const paused = !!active;
    run += ((paused ? 0 : 1) - run) * Math.min(1, dt * (paused ? 18 : 5)); // ease in/out skrócone o 50%
    const base = reduceMQ.matches ? 0 : (mob ? SPEED_MOBILE : SPEED_DESKTOP * u);
    vel *= Math.pow(active ? 1e-6 : 0.0025, dt); // rozpęd: −50% ease-out; przy aktywnej karcie gaśnie od razu, żeby karta nie uciekała spod kursora
    const size = setSize();
    offset += (base * run + vel) * dt;
    if (size > 0 && offset >= 0) offset = offset % size;          // ujemny tylko podczas wjazdu na ekran
    work.style.transform = mob
      ? `translate3d(${-offset}px, 0, 0)`
      : `translate3d(0, ${TOP * u - offset}px, 0)`;
    requestAnimationFrame(frame);
  }

  // desktop: kółko myszy przyspiesza (w obie strony)
  addEventListener("wheel", (e) => {
    if (isMobile()) return;
    e.preventDefault();
    vel = clamp(vel + (e.deltaY + e.deltaX) * 6 * unit(), -3000, 3000);
  }, { passive: false });
  next.addEventListener("click", () => { if (!isMobile()) vel = clamp(vel + 900 * unit(), -3000, 3000); });

  // ---------- Telefon: karuzela sama jedzie z prawej do lewej (pętla) ----------
  // stuknięcie / przytrzymanie karty → karuzela staje, pod kartą pojawia się podpis i gra animacja;
  // ponowne stuknięcie w zatrzymaną kartę otwiera stronę projektu; stuknięcie obok lub przeciągnięcie → jedzie dalej
  const SPEED_M = 26;                  // px/s
  const HOLD_MS = 350;                 // przytrzymanie = zatrzymanie
  let mOff = INTRO ? -innerWidth : 0, mVel = 0, mRun = 1, pid = null, startX = 0, startY = 0, lastX = 0, lastT = 0;
  let swiping = false, swiped = false, held = false, holdTimer = 0, mTarget = null;
  // aktywna karta płynnie wjeżdża na środek ekranu (widać całą grafikę)
  function centerOn(card) {
    const r = card.getBoundingClientRect();
    mTarget = mOff + (r.left + r.width / 2 - innerWidth / 2);
  }
  function mobileFrame(dt) {
    const size = setSize();
    const stop = swiping || !!active;
    mRun += ((stop ? 0 : 1) - mRun) * Math.min(1, dt * (stop ? 10 : 3));
    if (active && !swiping) mVel = 0;
    if (!swiping) { mOff += ((reduceMQ.matches ? 0 : SPEED_M) * mRun + mVel) * dt; mVel *= Math.pow(0.03, dt); }
    if (!active || swiping) mTarget = null;
    else if (mTarget != null) mOff += (mTarget - mOff) * Math.min(1, dt * 7);   // dojazd na środek ~0,5 s
    if (size > 0 && mOff >= 0 && !active) mOff = mOff % size;     // ujemny tylko podczas wjazdu; przy aktywnej karcie bez zawijania
    list.style.transform = `translate3d(${-mOff}px, 0, 0)`;
  }
  work.addEventListener("pointerdown", (e) => {
    if (!isMobile()) return;
    pid = e.pointerId; startX = lastX = e.clientX; startY = e.clientY; lastT = performance.now();
    swiping = false; swiped = false; held = false;
    const card = e.target.closest(".card");
    clearTimeout(holdTimer);
    if (card) holdTimer = setTimeout(() => { if (!swiping && active !== card) { held = true; setActive(card); centerOn(card); } }, HOLD_MS);
  });
  work.addEventListener("pointermove", (e) => {
    if (e.pointerId !== pid) return;
    if (!swiping && Math.abs(e.clientX - startX) > 8 && Math.abs(e.clientX - startX) > Math.abs(e.clientY - startY)) {
      swiping = true; clearTimeout(holdTimer); setActive(null); work.setPointerCapture(pid);
    }
    if (swiping) {
      const t = performance.now(), dx = e.clientX - lastX;
      mOff -= dx; mVel = clamp(-dx / Math.max(0.008, (t - lastT) / 1000), -2500, 2500); lastT = t;
    }
    lastX = e.clientX;
  });
  const endSwipe = (e) => {
    if (e.pointerId !== pid) return;
    pid = null; clearTimeout(holdTimer);
    if (swiping) { swiping = false; swiped = true; }
  };
  work.addEventListener("pointerup", endSwipe);
  work.addEventListener("pointercancel", endSwipe);
  // układ mobilny na komputerze (wąskie okno / podgląd): kółko i gładzik przesuwają karuzelę
  work.addEventListener("wheel", (e) => {
    if (!isMobile()) return;
    const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
    const pageScrolls = document.documentElement.scrollHeight > innerHeight + 2;
    if (Math.abs(e.deltaX) <= Math.abs(e.deltaY) && pageScrolls) return;   // pionowo: zwykłe przewijanie strony
    e.preventDefault();
    if (active) setActive(null);
    mOff += d; mVel = 0;
  }, { passive: false });
  work.addEventListener("contextmenu", (e) => { if (isMobile()) e.preventDefault(); });   // przytrzymanie bez menu linku
  list.addEventListener("click", (e) => {
    if (!isMobile()) return;
    const card = e.target.closest(".card");
    if (!card) return;
    if (swiped) { e.preventDefault(); swiped = false; return; }        // to był swipe
    if (held) { e.preventDefault(); held = false; return; }            // przytrzymanie: tylko zatrzymanie + podpis
    if (active !== card) { e.preventDefault(); setActive(card); centerOn(card); }   // 1. stuknięcie: stop + środek + podpis + animacja
  });                                                                   // 2. stuknięcie w zatrzymaną kartę: link
  document.addEventListener("click", (e) => { if (isMobile() && !e.target.closest(".card")) setActive(null); });

  mobileMQ.addEventListener("change", () => {
    setActive(null); render(); offset = 0; vel = 0; mOff = 0; mVel = 0;
    list.style.transform = work.style.transform = "";
  });
  requestAnimationFrame(frame);
})();
