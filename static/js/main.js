"use strict";

import { Mustache } from "./modules/mustache.js"
import { fetchMoeCounter, fetchBlogEntries, fetchBlogTags } from "./modules/api.js";
import { initGallery } from "./modules/gallery.js";

function rollArrayItem(array) {
  return array[Math.floor(Math.random()*array.length)];
}

function populateRandomImage() {
  const FUNNY_IMAGE_SET = [
    ["kyouko_pc.png", "Kyouko browsing the <a href=\"/blog\">blog</a>"],
    ["mari_emacs.png", "Shoutouts to witchmacs"],
    ["keiki_hello.gif", "Keiki is happy to see you here!!"],
    ["cirno_cpp.png", "The smartest will teach you!"],
    ["chen.png", "Chen is here too!"],
    ["flani_reimu.png", "Time, Dr. Freeman?"]
  ];

  const img_elem = document.getElementById("random-image");
  const caption_elem = document.getElementById("random-image-caption");
  if (!img_elem || !caption_elem) {
    return;
  }

  const [image, caption] = rollArrayItem(FUNNY_IMAGE_SET);
  img_elem.src = `/image/funnies/${image}`;
  caption_elem.innerHTML = caption;
}

function randomize404() {
  const NOT_FOUND_IMAGE_SET = [
    "404_marisad.png",
    "404_cino.png",
    "404_kogasa.png",
    "404_okina.png",
  ];

  const img = document.getElementById("404-image");
  if (!img) {
    return;
  }
  const image = rollArrayItem(NOT_FOUND_IMAGE_SET);
  img.src = `/image/funnies/${image}`;
}

function formatBlogDate(ms) {
  const d = new Date(parseInt(ms, 10));
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}/${month}/${day}`;
}

async function searchBlog() {
  const [entries, allTags] = await Promise.all([
    fetchBlogEntries(),
    fetchBlogTags(),
  ]);
  const templ = document.getElementById("templ-blog-entry").innerHTML;
  const input = document.getElementById("blog-search-input");
  const tagInput = document.getElementById("blog-tag-input");
  const suggestionsElem = document.getElementById("blog-tag-suggestions");
  const activeTagsElem = document.getElementById("blog-active-tags");
  const elem = document.getElementById("blog-entries");
  const paginationElem = document.getElementById("blog-pagination");
  const titleElem = document.getElementById("blog-entries-title");
  if (!input || !elem) {
    return;
  }

  const pageSize = parseInt(elem.dataset.pageSize || "10", 10) || 10;
  const staticTag = elem.dataset.activeTag || "";
  const staticPage = parseInt(elem.dataset.currentPage || "1", 10) || 1;
  let highlightedIndex = -1;
  let currentSuggestions = [];

  const parseStateFromUrl = (useStaticFallback) => {
    const params = new URLSearchParams(window.location.search);
    const urlTags = params.getAll("tag").filter(Boolean);
    const urlPage = parseInt(params.get("page") || "", 10);
    const query = params.get("q") || "";
    const tags = new Set(
      urlTags.length > 0
        ? urlTags
        : useStaticFallback && staticTag
          ? [staticTag]
          : []
    );
    const page =
      Number.isFinite(urlPage) && urlPage >= 1
        ? urlPage
        : useStaticFallback
          ? staticPage
          : 1;
    return { tags, page, query };
  };

  let state = parseStateFromUrl(true);
  input.value = state.query;

  const buildUrl = () => {
    const params = new URLSearchParams();
    for (const tag of state.tags) {
      params.append("tag", tag);
    }
    if (state.page > 1) {
      params.set("page", String(state.page));
    }
    if (state.query.trim() !== "") {
      params.set("q", state.query);
    }
    const qs = params.toString();
    return qs ? `/blog/?${qs}` : "/blog/";
  };

  const syncUrl = (replace = false) => {
    const target = buildUrl();
    const current = window.location.pathname + window.location.search;
    if (current !== target) {
      if (replace) {
        window.history.replaceState(null, "", target);
      } else {
        window.history.pushState(null, "", target);
      }
    }
  };

  const renderActiveTags = () => {
    if (!activeTagsElem) {
      return;
    }
    if (state.tags.size === 0) {
      activeTagsElem.hidden = true;
      activeTagsElem.innerHTML = "";
      return;
    }
    activeTagsElem.hidden = false;
    activeTagsElem.innerHTML = "";
    for (const tag of state.tags) {
      const a = document.createElement("a");
      a.className = "post-tag post-tag-active";
      a.href = "/blog/";
      a.dataset.removeTag = tag;
      a.textContent = `${tag} ×`;
      activeTagsElem.appendChild(a);
    }
    const clear = document.createElement("a");
    clear.className = "post-tag";
    clear.href = "/blog/";
    clear.dataset.clearTags = "1";
    clear.textContent = "Clear";
    activeTagsElem.appendChild(clear);
  };

  const hideSuggestions = () => {
    if (!suggestionsElem) {
      return;
    }
    suggestionsElem.hidden = true;
    suggestionsElem.innerHTML = "";
    highlightedIndex = -1;
    currentSuggestions = [];
  };

  const renderSuggestions = () => {
    if (!tagInput || !suggestionsElem) {
      return;
    }
    const q = tagInput.value.trim().toLowerCase();
    currentSuggestions = allTags.filter(
      (t) => !state.tags.has(t.name) && (q === "" || t.name.toLowerCase().includes(q))
    );
    if (currentSuggestions.length === 0) {
      hideSuggestions();
      return;
    }
    highlightedIndex = Math.min(highlightedIndex, currentSuggestions.length - 1);
    suggestionsElem.innerHTML = "";
    currentSuggestions.forEach((tag, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "blog-tag-suggestion" +
        (idx === highlightedIndex ? " blog-tag-suggestion-active" : "");
      btn.dataset.tag = tag.name;

      const nameSpan = document.createElement("span");
      nameSpan.textContent = tag.name;

      const countSpan = document.createElement("span");
      countSpan.className = "blog-tag-count";
      countSpan.textContent = `(${tag.count})`;

      btn.appendChild(nameSpan);
      btn.appendChild(countSpan);
      suggestionsElem.appendChild(btn);
    });
    suggestionsElem.hidden = false;
  };

  const selectTag = (tagName) => {
    if (!tagName) {
      return;
    }
    state.tags.add(tagName);
    state.page = 1;
    if (tagInput) {
      tagInput.value = "";
    }
    hideSuggestions();
    render({ sync: true, replace: false });
  };

  const renderPagination = (totalPages) => {
    if (!paginationElem) {
      return;
    }
    if (totalPages <= 1) {
      paginationElem.hidden = true;
      paginationElem.innerHTML = "";
      return;
    }
    paginationElem.hidden = false;
    const parts = [];
    if (state.page > 1) {
      parts.push(
        `<a class="post-tag" href="/blog/?page=${state.page - 1}" data-page="${state.page - 1}">&lt; Prev</a>`
      );
    }
    for (let p = 1; p <= totalPages; p++) {
      const activeClass = p === state.page ? " post-tag-active" : "";
      parts.push(
        `<a class="post-tag${activeClass}" href="/blog/?page=${p}" data-page="${p}">${p}</a>`
      );
    }
    if (state.page < totalPages) {
      parts.push(
        `<a class="post-tag" href="/blog/?page=${state.page + 1}" data-page="${state.page + 1}">Next &gt;</a>`
      );
    }
    paginationElem.innerHTML = parts.join("");
  };

  const render = ({ sync = false, replace = false } = {}) => {
    const q = state.query.trim().toLowerCase();
    const filtered = entries.filter((entry) => {
      const entryTags = entry.tags || [];
      for (const tag of state.tags) {
        if (!entryTags.includes(tag)) {
          return false;
        }
      }
      if (q === "") {
        return true;
      }
      const nameMatch = (entry.name || "").toLowerCase().includes(q);
      const subMatch = (entry.subtitle || "").toLowerCase().includes(q);
      return nameMatch || subMatch;
    });

    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    state.page = Math.min(Math.max(1, state.page), totalPages);

    const start = (state.page - 1) * pageSize;
    const pageItems = filtered.slice(start, start + pageSize);

    if (pageItems.length === 0) {
      elem.innerHTML = "<p>Nothing found :(</p>";
    } else {
      elem.innerHTML = Mustache.render(templ, {
        entries: pageItems.map((entry) => ({
          name: entry.name || "Untitled",
          subtitle: (entry.subtitle || "").trim() || "I'm lazy and didn't put a subtitle here :p",
          url: entry.url,
          date: formatBlogDate(entry.date),
        })),
      });
    }

    renderActiveTags();
    renderPagination(totalPages);
    if (titleElem) {
      titleElem.textContent =
        state.tags.size > 0
          ? `Blog entries — ${Array.from(state.tags).join(", ")}`
          : "Blog entries";
    }
    if (sync) {
      syncUrl(replace);
    }
  };

  render({ sync: true, replace: true });

  input.addEventListener("input", (ev) => {
    state.query = ev.target.value;
    state.page = 1;
    render({ sync: true, replace: true });
  });

  if (tagInput && suggestionsElem) {
    tagInput.addEventListener("focus", () => {
      renderSuggestions();
    });

    tagInput.addEventListener("input", () => {
      highlightedIndex = 0;
      renderSuggestions();
    });

    tagInput.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        if (suggestionsElem.hidden) {
          renderSuggestions();
        }
        if (currentSuggestions.length > 0) {
          highlightedIndex = (highlightedIndex + 1) % currentSuggestions.length;
          renderSuggestions();
        }
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        if (currentSuggestions.length > 0) {
          highlightedIndex =
            (highlightedIndex - 1 + currentSuggestions.length) %
            currentSuggestions.length;
          renderSuggestions();
        }
      } else if (ev.key === "Enter") {
        if (!suggestionsElem.hidden && currentSuggestions.length > 0) {
          ev.preventDefault();
          const idx = highlightedIndex >= 0 ? highlightedIndex : 0;
          selectTag(currentSuggestions[idx].name);
        }
      } else if (ev.key === "Escape") {
        hideSuggestions();
      }
    });

    suggestionsElem.addEventListener("mousedown", (ev) => {
      const btn = ev.target.closest("button[data-tag]");
      if (!btn) {
        return;
      }
      ev.preventDefault();
      selectTag(btn.dataset.tag);
    });

    document.addEventListener("click", (ev) => {
      if (!ev.target.closest(".blog-tag-search")) {
        hideSuggestions();
      }
    });
  }

  if (activeTagsElem) {
    activeTagsElem.addEventListener("click", (ev) => {
      const link = ev.target.closest("a");
      if (!link) {
        return;
      }
      ev.preventDefault();
      if (link.dataset.clearTags) {
        state.tags.clear();
      } else if (link.dataset.removeTag) {
        state.tags.delete(link.dataset.removeTag);
      }
      state.page = 1;
      render({ sync: true, replace: false });
    });
  }

  if (paginationElem) {
    paginationElem.addEventListener("click", (ev) => {
      const link = ev.target.closest("a[data-page]");
      if (!link) {
        return;
      }
      ev.preventDefault();
      const targetPage = parseInt(link.dataset.page || "1", 10);
      if (Number.isFinite(targetPage) && targetPage >= 1) {
        state.page = targetPage;
        render({ sync: true, replace: false });
      }
    });
  }

  window.addEventListener("popstate", () => {
    state = parseStateFromUrl(false);
    input.value = state.query;
    render({ sync: false });
  });
}

async function populateCounter() {
  const counter = document.getElementById("moe-counter");
	counter.innerHTML = fetchMoeCounter(0);
}

export default async function main(page_name) {
  const PAGE_CALLBACKS = new Map([
    ["index", populateCounter],
    ["not-found", randomize404],
    ["blog", searchBlog],
  ])
  populateRandomImage();
  randomize404();
  initGallery();
  const callback = PAGE_CALLBACKS.get(page_name);
  if (callback) {
    callback();
  }
}
