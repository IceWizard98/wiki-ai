document.addEventListener("DOMContentLoaded", () => {
  const prose = document.querySelector(".prose");
  const tocList = document.getElementById("toc-list");
  const tocListMobile = document.getElementById("toc-list-mobile");
  const tocSection = document.getElementById("toc-section");
  const tocFab = document.getElementById("toc-fab");
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!prose) return;

  const headings = prose.querySelectorAll("h2, h3");

  // Hide TOC section + FAB if no headings
  if (headings.length === 0) {
    if (tocSection) tocSection.remove();
    if (tocFab) tocFab.style.display = "none";
    return;
  }

  // Build TOC items in both desktop list and mobile drawer list
  function buildTocItem(h, i, container) {
    if (!container) return null;
    const id = "section-" + i;
    h.id = id;

    // Anchor link on heading
    const anchor = document.createElement("a");
    anchor.href = "#" + id;
    anchor.className = "heading-anchor ml-2 opacity-0 group-hover:opacity-100 text-ink-400 dark:text-ink-600 transition-opacity";
    anchor.setAttribute("aria-label", "Link a questa sezione");
    anchor.innerHTML = "#";
    anchor.style.fontSize = "0.75em";
    anchor.style.textDecoration = "none";
    h.classList.add("group");
    h.appendChild(anchor);

    const li = document.createElement("li");
    const a = document.createElement("a");
    a.href = "#" + id;
    a.textContent = h.textContent.replace("#", "").trim();

    if (h.tagName === "H2") {
      a.className = "sidebar-link font-medium";
      a.style.color = "var(--ink)";
    } else {
      a.className = "sidebar-link pl-3";
      a.style.color = "var(--ink-muted)";
    }

    // Close drawer on mobile TOC click
    a.addEventListener("click", () => {
      if (window.closeTocDrawer) closeTocDrawer();
    });

    li.appendChild(a);
    container.appendChild(li);
    return a;
  }

  const desktopLinks = [];
  const mobileLinks = [];

  headings.forEach((h, i) => {
    const da = buildTocItem(h, i, tocList);
    if (da) desktopLinks.push(da);

    if (tocListMobile) {
      const li2 = document.createElement("li");
      const a2 = document.createElement("a");
      a2.href = "#section-" + i;
      a2.textContent = h.textContent.replace("#", "").trim();
      a2.className = h.tagName === "H2" ? "block py-1.5 px-2 rounded font-medium text-sm" : "block py-1.5 px-5 rounded text-sm";
      a2.style.color = "var(--ink)";
      a2.addEventListener("click", () => { if (window.closeTocDrawer) closeTocDrawer(); });
      a2.addEventListener("mouseenter", () => { a2.style.background = "var(--surface-2, var(--surface))"; });
      a2.addEventListener("mouseleave", () => { a2.style.background = ""; });
      li2.appendChild(a2);
      tocListMobile.appendChild(li2);
      mobileLinks.push(a2);
    }
  });

  // Scroll spy
  if (!prefersReduced) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const id = entry.target.id;
            const idx = Array.from(headings).findIndex(h => h.id === id);

            desktopLinks.forEach((a, i) => {
              if (i === idx) {
                a.style.color = "var(--spark)";
                a.style.fontWeight = "600";
              } else {
                a.style.color = a.classList.contains("pl-3") ? "var(--ink-muted)" : "var(--ink)";
                a.style.fontWeight = a.classList.contains("pl-3") ? "400" : "500";
              }
            });

            mobileLinks.forEach((a, i) => {
              a.style.color = i === idx ? "var(--spark)" : "var(--ink)";
            });
          }
        });
      },
      { rootMargin: "-15% 0px -70% 0px" }
    );
    headings.forEach((h) => observer.observe(h));
  }
});
