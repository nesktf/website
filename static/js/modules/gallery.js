"use strict";

function parseManifest(manifestElem) {
  try {
    const data = JSON.parse(manifestElem.textContent || "[]");
    if (!Array.isArray(data)) {
      return [];
    }
    return data.filter((item) => item && typeof item.src === "string" && item.src.length > 0);
  } catch {
    return [];
  }
}

export function initGallery(root = document) {
  const manifestElem = root.querySelector("script[data-gallery-manifest]");
  if (!manifestElem) {
    return null;
  }

  const items = parseManifest(manifestElem);
  if (items.length === 0) {
    return null;
  }

  const openButtons = Array.from(root.querySelectorAll("[data-gallery-open]"));
  for (const btn of openButtons) {
    btn.hidden = false;
  }

  const modal = document.createElement("div");
  modal.className = "gallery-modal";
  modal.hidden = true;
  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");
  modal.setAttribute("aria-label", "Media gallery");

  modal.innerHTML = `
    <div class="gallery-dialog">
      <div class="gallery-topbar">
        <span class="gallery-counter"></span>
        <button type="button" class="post-tag gallery-close" aria-label="Close gallery">×</button>
      </div>
      <div class="gallery-stage"></div>
      <p class="gallery-caption" hidden></p>
      <div class="gallery-controls">
        <button type="button" class="post-tag gallery-prev">&lt; Prev</button>
        <button type="button" class="post-tag gallery-next">Next &gt;</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  const counterElem = modal.querySelector(".gallery-counter");
  const closeBtn = modal.querySelector(".gallery-close");
  const stageElem = modal.querySelector(".gallery-stage");
  const captionElem = modal.querySelector(".gallery-caption");
  const controlsElem = modal.querySelector(".gallery-controls");
  const prevBtn = modal.querySelector(".gallery-prev");
  const nextBtn = modal.querySelector(".gallery-next");

  if (items.length <= 1) {
    controlsElem.hidden = true;
  }

  let lastIndex = 0;
  let isOpen = false;

  const stopActiveVideo = () => {
    const video = stageElem.querySelector("video");
    if (video) {
      video.pause();
    }
  };

  const renderSlide = (index) => {
    stopActiveVideo();
    const item = items[index];
    stageElem.innerHTML = "";

    if (item.type === "video") {
      const video = document.createElement("video");
      video.className = "gallery-media";
      video.controls = true;
      video.loop = true;
      const source = document.createElement("source");
      source.src = item.src;
      if (item.mime) {
        source.type = item.mime;
      }
      video.appendChild(source);
      stageElem.appendChild(video);
    } else {
      const img = document.createElement("img");
      img.className = "gallery-media";
      img.src = item.src;
      img.alt = item.alt || "";
      if (item.title) {
        img.title = item.title;
      }
      stageElem.appendChild(img);
    }

    counterElem.textContent = `${index + 1} / ${items.length}`;
    if (item.title) {
      captionElem.textContent = item.title;
      captionElem.hidden = false;
    } else {
      captionElem.textContent = "";
      captionElem.hidden = true;
    }
  };

  const openAt = (index) => {
    const normalized = ((index % items.length) + items.length) % items.length;
    lastIndex = normalized;
    isOpen = true;
    renderSlide(lastIndex);
    modal.hidden = false;
    document.body.classList.add("gallery-open");
  };

  const close = () => {
    if (!isOpen) {
      return;
    }
    stopActiveVideo();
    isOpen = false;
    modal.hidden = true;
    document.body.classList.remove("gallery-open");
  };

  const step = (delta) => {
    if (items.length <= 1) {
      return;
    }
    openAt(lastIndex + delta);
  };

  for (const btn of openButtons) {
    btn.addEventListener("click", () => openAt(lastIndex));
  }

  const imageIndexBySrc = new Map();
  items.forEach((item, idx) => {
    if (item.type !== "video" && !imageIndexBySrc.has(item.src)) {
      imageIndexBySrc.set(item.src, idx);
    }
  });

  for (const img of root.querySelectorAll("img")) {
    let idx = -1;
    if (img.dataset.galleryIndex !== undefined) {
      const parsed = parseInt(img.dataset.galleryIndex, 10);
      if (Number.isFinite(parsed) && parsed >= 0 && parsed < items.length) {
        idx = parsed;
      }
    } else {
      const rawSrc = img.getAttribute("src") || "";
      if (imageIndexBySrc.has(rawSrc)) {
        idx = imageIndexBySrc.get(rawSrc);
      }
    }
    if (idx >= 0) {
      img.classList.add("gallery-clickable");
      img.addEventListener("click", () => openAt(idx));
    }
  }

  closeBtn.addEventListener("click", close);
  prevBtn.addEventListener("click", () => step(-1));
  nextBtn.addEventListener("click", () => step(1));

  modal.addEventListener("click", (ev) => {
    if (ev.target === modal) {
      close();
    }
  });

  document.addEventListener("keydown", (ev) => {
    if (!isOpen) {
      return;
    }
    if (ev.key === "Escape") {
      ev.preventDefault();
      close();
    } else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      step(-1);
    } else if (ev.key === "ArrowRight") {
      ev.preventDefault();
      step(1);
    }
  });

  return { openAt, close, step };
}
