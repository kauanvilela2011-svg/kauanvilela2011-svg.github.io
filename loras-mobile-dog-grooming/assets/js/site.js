(() => {
  "use strict";

  window.__siteReady = true;

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const mobileQuery = window.matchMedia("(max-width: 720px)");
  const nav = document.getElementById("nav");
  const video = document.getElementById("heroVideo");

  const onMediaChange = (query, handler) => {
    if (typeof query.addEventListener === "function") query.addEventListener("change", handler);
    else if (typeof query.addListener === "function") query.addListener(handler);
  };

  /* ---------- Hero film ---------- */
  const filmSource = () => {
    if (!video) return "";
    return (mobileQuery.matches ? video.dataset.srcMobile : video.dataset.srcDesktop) || "";
  };

  const loadFilm = () => {
    if (!video || reduceMotion.matches) return;
    const src = filmSource();
    if (src && video.getAttribute("src") !== src) {
      video.setAttribute("src", src);
      video.load();
    }
  };

  const playFilm = () => {
    if (!video || reduceMotion.matches) return;
    loadFilm();
    video.muted = true;
    video.loop = true;
    video.playsInline = true;
    const attempt = video.play();
    if (attempt && typeof attempt.catch === "function") attempt.catch(() => {});
  };

  if (video) {
    video.addEventListener("playing", () => video.classList.add("is-ready"), { once: true });
    video.addEventListener("canplay", playFilm, { once: true });
    window.addEventListener("load", playFilm, { once: true });
    loadFilm();

    if ("IntersectionObserver" in window) {
      const filmObserver = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) playFilm();
            else video.pause();
          });
        },
        { threshold: 0.04 }
      );
      filmObserver.observe(video);
    }

    document.addEventListener("visibilitychange", () => {
      if (document.hidden) video.pause();
      else playFilm();
    });

    onMediaChange(reduceMotion, () => {
      if (reduceMotion.matches) video.pause();
      else playFilm();
    });

    onMediaChange(mobileQuery, () => {
      if (!reduceMotion.matches) {
        loadFilm();
        playFilm();
      }
    });
  }

  /* ---------- Reveal on first entry ---------- */
  const revealItems = Array.from(document.querySelectorAll("[data-reveal]"));
  if (reduceMotion.matches || !("IntersectionObserver" in window)) {
    revealItems.forEach((item) => item.classList.add("is-in"));
  } else {
    const revealObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-in");
          observer.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -7% 0px", threshold: 0.06 }
    );
    revealItems.forEach((item) => revealObserver.observe(item));
  }

  /* ---------- Transform-only parallax ---------- */
  const parallaxItems = Array.from(document.querySelectorAll("[data-parallax], [data-depth]")).map((el) => ({
    el,
    speed: Number.parseFloat(el.dataset.parallax ?? el.dataset.depth ?? "0") || 0,
  }));

  let ticking = false;
  let lastScrollY = window.scrollY;
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  const update = () => {
    ticking = false;
    const y = window.scrollY;
    if (nav) {
      nav.classList.toggle("is-scrolled", y > 24);
      if (y < 200) {
        nav.classList.remove("is-hidden");
      } else if (y > lastScrollY + 2) {
        nav.classList.add("is-hidden");
      } else if (y < lastScrollY - 2) {
        nav.classList.remove("is-hidden");
      }
    }
    lastScrollY = y;
    if (reduceMotion.matches) return;

    const viewport = window.innerHeight;
    parallaxItems.forEach(({ el, speed }) => {
      const rect = el.getBoundingClientRect();
      const distance = rect.top + rect.height / 2 - viewport / 2;
      const offset = clamp(-distance * speed, -56, 56);
      el.style.transform = `translate3d(0, ${offset.toFixed(2)}px, 0)`;
    });
  };

  if (nav) nav.addEventListener("focusin", () => nav.classList.remove("is-hidden"));

  const requestTick = () => {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(update);
  };

  window.addEventListener("scroll", requestTick, { passive: true });
  window.addEventListener("resize", requestTick, { passive: true });
  window.addEventListener("orientationchange", requestTick, { passive: true });
  onMediaChange(reduceMotion, requestTick);
  update();

  /* ---------- Open / closed status, in Cape Coral time ---------- */
  const schedule = {
    0: [7 * 60, 19 * 60], // Sunday
    1: [7 * 60 + 30, 19 * 60], // Monday
    2: [7 * 60 + 30, 19 * 60],
    3: [7 * 60 + 30, 19 * 60],
    4: [7 * 60 + 30, 19 * 60],
    5: [7 * 60, 19 * 60], // Friday
    6: [7 * 60 + 30, 19 * 60], // Saturday
  };
  const dayIndex = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
  const dayNames = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

  const formatTime = (minutes) => {
    const hour24 = Math.floor(minutes / 60);
    const minute = minutes % 60;
    const suffix = hour24 >= 12 ? "PM" : "AM";
    const hour12 = hour24 % 12 || 12;
    return `${hour12}${minute ? `:${String(minute).padStart(2, "0")}` : ""} ${suffix}`;
  };

  const readCapeCoralTime = () => {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone: "America/New_York",
      weekday: "short",
      month: "numeric",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).formatToParts(new Date());
    const map = {};
    parts.forEach((part) => {
      map[part.type] = part.value;
    });
    return {
      day: dayIndex[map.weekday] ?? new Date().getDay(),
      month: Number(map.month),
      date: Number(map.day),
      minutes: (Number(map.hour) % 24) * 60 + Number(map.minute),
    };
  };

  const updateStatus = () => {
    const now = readCapeCoralTime();
    const statusNodes = document.querySelectorAll("[data-status]");
    if (!statusNodes.length) return;

    const isHoliday = now.month === 12 && (now.date === 24 || now.date === 25);
    let text = "";
    let state = "is-open";

    if (isHoliday) {
      state = "is-holiday";
      text = "Holiday hours may differ — call ahead";
    } else {
      const [open, close] = schedule[now.day];
      if (now.minutes >= open && now.minutes < close) {
        state = "is-open";
        text = `Open now · Closes ${formatTime(close)}`;
      } else {
        let nextDay = now.day;
        if (now.minutes >= close) nextDay = (now.day + 1) % 7;
        const nextOpen = schedule[nextDay][0];
        const when = nextDay === now.day ? "today" : dayNames[nextDay];
        state = "is-closed";
        text = `Closed · Opens ${formatTime(nextOpen)} ${when}`;
      }
    }

    statusNodes.forEach((node) => {
      node.classList.remove("is-open", "is-closed", "is-holiday");
      node.classList.add(state);
      const label = node.querySelector(".status__text");
      if (label) label.textContent = text;
    });

    document.querySelectorAll(".hrtable tr[data-day]").forEach((row) => {
      row.classList.toggle("is-today", Number(row.dataset.day) === now.day);
    });
  };

  updateStatus();
  window.setInterval(updateStatus, 60 * 1000);

  /* ---------- Year ---------- */
  document.querySelectorAll("[data-year]").forEach((node) => {
    node.textContent = String(new Date().getFullYear());
  });
})();
