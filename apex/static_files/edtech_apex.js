/* EdTech Curriculum Operations Suite - Oracle APEX Client Renderer (SVG Models + Kid Question Bank + HTML/PDF) */
window.EdTechApex = (function () {
  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderMathSvg(visualType, vp) {
    vp = vp || {};
    if (visualType === "fraction_bar") {
      const total = Math.max(2, Number(vp.total || 8));
      const shaded = Math.min(total, Number(vp.shaded || 3));
      const w = 300 / total;
      let rects = "";
      for (let i = 0; i < total; i++) {
        rects += `<rect x="${(10 + i * w).toFixed(1)}" y="10" width="${w.toFixed(1)}" height="34" fill="${i < shaded ? "#3b82f6" : "#f1f5f9"}" stroke="#334155" stroke-width="1.5"/>`;
      }
      return `<svg width="320" height="58" viewBox="0 0 320 58" role="img" aria-label="Fraction bar ${shaded} of ${total}">${rects}</svg>`;
    }
    if (visualType === "compensation_jump") {
      return (
        `<svg width="320" height="72" viewBox="0 0 320 72" role="img" aria-label="Compensation number line">` +
        `<line x1="20" y1="48" x2="300" y2="48" stroke="#334155" stroke-width="2"/>` +
        `<circle cx="45" cy="48" r="4" fill="#d97706"/><text x="38" y="65" font-size="12">39</text>` +
        `<circle cx="115" cy="48" r="4" fill="#059669"/><text x="108" y="65" font-size="12">40</text>` +
        `<circle cx="275" cy="48" r="4" fill="#2563eb"/><text x="268" y="65" font-size="12">65</text>` +
        `<path d="M45 44 Q80 14 115 44" fill="none" stroke="#d97706" stroke-width="2"/><text x="72" y="20" font-size="11">+1</text>` +
        `<path d="M115 44 Q195 8 275 44" fill="none" stroke="#2563eb" stroke-width="2"/><text x="185" y="18" font-size="11">+25</text>` +
        `</svg>`
      );
    }
    if (visualType === "triangle") {
      const lbls = vp.labels || ["A", "B", "C"];
      const sides = vp.sides || [4, 5, 7];
      return (
        `<svg width="300" height="86" viewBox="0 0 300 86" role="img" aria-label="Labeled triangle">` +
        `<polygon points="35,68 165,68 100,16" fill="#ede9fe" stroke="#7c3aed" stroke-width="2"/>` +
        `<text x="22" y="74" font-size="12">${esc(lbls[0])}</text>` +
        `<text x="170" y="74" font-size="12">${esc(lbls[1])}</text>` +
        `<text x="97" y="13" font-size="12">${esc(lbls[2])}</text>` +
        `<text x="190" y="40" font-size="11">Sides: ${esc(sides.join(", "))} cm</text>` +
        `<text x="190" y="56" font-size="10" fill="#059669">Not drawn to scale</text>` +
        `</svg>`
      );
    }
    return (
      `<svg width="300" height="58" viewBox="0 0 300 58" role="img" aria-label="Singapore bar model">` +
      `<rect x="10" y="8" width="280" height="18" fill="#dbeafe" stroke="#2563eb"/>` +
      `<rect x="10" y="32" width="165" height="18" fill="#d1fae5" stroke="#059669"/>` +
      `<rect x="175" y="32" width="115" height="18" fill="#fef3c7" stroke="#d97706"/>` +
      `</svg>`
    );
  }

  function renderKidQuestionBank(containerId, questionBank) {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (!Array.isArray(questionBank) || questionBank.length === 0) {
      el.innerHTML = "<p>No kid-level questions generated yet.</p>";
      return;
    }

    el.innerHTML = questionBank
      .map((q, idx) => {
        const opts = Object.entries(q.options || {})
          .map(
            ([k, v]) =>
              `<button type="button" class="kid-opt-btn" data-q="${idx}" data-opt="${esc(k)}"><strong>${esc(k)}.</strong> ${esc(v)}</button>`
          )
          .join("");
        return (
          `<div class="kid-q-card" data-qidx="${idx}">` +
          `<div class="edtech-badge edtech-badge-info">${esc(q.kidBadge || "Check")} • ${esc(q.standardCode || "")} • DOK-${esc(q.dok || 2)}</div>` +
          `<h4 style="margin:8px 0;">Q${idx + 1}. ${esc(q.prompt)}</h4>` +
          `<div class="svg-stage-box">${renderMathSvg(q.visualType, q.visualParams)}</div>` +
          `<div class="kid-opts">${opts}</div>` +
          `<div class="kid-feedback" id="apex-kid-fb-${idx}"></div>` +
          `</div>`
        );
      })
      .join("");

    el.querySelectorAll(".kid-opt-btn").forEach((btn) => {
      btn.addEventListener("click", function () {
        const idx = Number(this.dataset.q);
        const chosen = this.dataset.opt;
        const q = questionBank[idx];
        const card = this.closest(".kid-q-card");
        card.querySelectorAll(".kid-opt-btn").forEach((b) => b.classList.remove("is-right", "is-wrong"));
        const isRight = chosen === q.correctOption;
        this.classList.add(isRight ? "is-right" : "is-wrong");
        const fb = document.getElementById(`apex-kid-fb-${idx}`);
        fb.style.color = isRight ? "#065f46" : "#991b1b";
        fb.textContent = (q.optionFeedback && q.optionFeedback[chosen]) || (isRight ? "Great job!" : "Check the visual model!");
      });
    });
  }

  function downloadHtmlFile(filename, htmlContent) {
    const blob = new Blob([htmlContent], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "k8_math_planner.html";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  return { renderMathSvg, renderKidQuestionBank, downloadHtmlFile };
})();
