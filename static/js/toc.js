document.addEventListener("DOMContentLoaded", () => {
  const prose = document.querySelector(".prose");
  const tocList = document.getElementById("toc-list");
  const tocSection = document.getElementById("toc-section");

  if (!prose || !tocList) return;

  const headings = prose.querySelectorAll("h2, h3");

  if (headings.length === 0) {
    if (tocSection) tocSection.remove();
    return;
  }

  headings.forEach((h, i) => {
    const id = "section-" + i;
    h.id = id;

    const li = document.createElement("li");
    const a = document.createElement("a");
    a.href = "#" + id;
    a.textContent = h.textContent;

    if (h.tagName === "H2") {
      a.className = "sidebar-link font-medium text-slate-700";
    } else {
      a.className = "sidebar-link pl-3 text-slate-500";
    }

    li.appendChild(a);
    tocList.appendChild(li);
  });

  // Evidenzia sezione attiva mentre si scrolla
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          tocList.querySelectorAll("a").forEach((a) => {
            a.classList.toggle("text-accent-600", a.getAttribute("href") === "#" + id);
            a.classList.toggle("text-slate-700", a.getAttribute("href") !== "#" + id && !a.classList.contains("pl-3"));
            a.classList.toggle("text-slate-500", a.getAttribute("href") !== "#" + id && a.classList.contains("pl-3"));
          });
        }
      });
    },
    { rootMargin: "-20% 0px -70% 0px" }
  );

  headings.forEach((h) => observer.observe(h));
});
