/* Craft & Coin — lightweight progressive enhancements (no dependencies). */
(function () {
  "use strict";

  /* Reading progress bar (article pages only) */
  var progress = document.querySelector(".reading-progress");
  var article = document.querySelector(".post-body");
  if (progress && article) {
    var ticking = false;
    var update = function () {
      var rect = article.getBoundingClientRect();
      var total = rect.height - window.innerHeight;
      var scrolled = Math.min(Math.max(-rect.top, 0), Math.max(total, 1));
      var pct = total > 0 ? (scrolled / total) * 100 : 0;
      progress.style.width = pct.toFixed(2) + "%";
      ticking = false;
    };
    window.addEventListener(
      "scroll",
      function () {
        if (!ticking) {
          ticking = true;
          window.requestAnimationFrame(update);
        }
      },
      { passive: true }
    );
    window.addEventListener("resize", update, { passive: true });
    update();
  }

  /* Table of contents scroll-spy */
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll(".toc-link"));
  if (tocLinks.length && "IntersectionObserver" in window) {
    var pairs = [];
    tocLinks.forEach(function (link) {
      var raw = link.getAttribute("href") || "";
      if (raw.charAt(0) !== "#") return;
      var id = raw.slice(1);
      try {
        id = decodeURIComponent(id);
      } catch (e) {
        /* keep raw */
      }
      var target = document.getElementById(id);
      if (target) pairs.push({ link: link, target: target });
    });

    var setActive = function (activeLink) {
      tocLinks.forEach(function (l) {
        l.classList.toggle("is-active", l === activeLink);
      });
    };

    var visible = {};
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          visible[entry.target.id] = entry.isIntersecting;
        });
        var first = null;
        for (var i = 0; i < pairs.length; i++) {
          if (visible[pairs[i].target.id]) {
            first = pairs[i];
            break;
          }
        }
        if (first) setActive(first.link);
      },
      { rootMargin: "-96px 0px -68% 0px", threshold: 0 }
    );
    pairs.forEach(function (p) {
      observer.observe(p.target);
    });
  }
  /* Language switcher: remember the visitor's manual choice and close on outside click */
  var langSwitch = document.querySelector(".lang-switch");
  if (langSwitch) {
    Array.prototype.slice.call(langSwitch.querySelectorAll(".lang-option")).forEach(function (link) {
      link.addEventListener("click", function () {
        var code = link.getAttribute("data-lang");
        if (!code) return;
        try {
          window.localStorage.setItem("craftcoin_lang", code);
        } catch (e) {
          /* storage blocked: ignore */
        }
      });
    });
    document.addEventListener("click", function (event) {
      if (langSwitch.hasAttribute("open") && !langSwitch.contains(event.target)) {
        langSwitch.removeAttribute("open");
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && langSwitch.hasAttribute("open")) {
        langSwitch.removeAttribute("open");
        var summary = langSwitch.querySelector("summary");
        if (summary) summary.focus();
      }
    });
  }
})();
