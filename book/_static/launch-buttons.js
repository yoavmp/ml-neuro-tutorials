/*
 * WP12 -- per-page "Open in Colab" article-header button.
 *
 * Background
 * ----------
 * `book/_config.yml` deliberately does NOT enable sphinx-book-theme's built-in
 * `launch_buttons.colab_url` (see the comment there, WP07): that feature builds
 * one Colab URL per page from `repository.branch` + the CANONICAL Jupyter Book
 * source path (e.g. `book/chapters/chapter_02/exercise_02.ipynb`), which embeds
 * iframes and MyST directives that only render inside Sphinx. Opening that file
 * in Colab is broken, not just less nice.
 *
 * Every chapter's canonical notebook has a matching PORTABLE notebook under
 * `book/downloads/<chapter>/` (scripts/build_portable_notebook.py) that is a
 * plain, self-contained Colab/Jupyter notebook. The chapter opening ("Run or
 * download this notebook") already links to it directly. This script adds a
 * second, always-visible control in the same place the theme puts its own
 * download button -- the article header -- so the Colab destination does not
 * depend on a reader noticing the opening admonition.
 *
 * This is a static, explicit page -> portable-notebook mapping (checked by
 * interactive/e2e-book/launch-buttons.spec.ts against the *built* HTML), not a
 * guess from the current URL pattern: unmapped pages (Introduction, Contents,
 * and the titled placeholder Exercises 10 and 11, neither of which has a
 * mapped portable notebook here) get no button.
 *
 * WP41R/WP42/WP44/WP45/WP46/WP47/WP52/WP57/WP61D: chapter_01/exercise_01.html,
 * chapter_02/exercise_02.html, chapter_03/exercise_03.html,
 * chapter_04/exercise_04.html, chapter_05/exercise_05.html,
 * chapter_06/exercise_06.html, chapter_07/exercise_07.html,
 * chapter_08/exercise_08.html, chapter_09/exercise_09.html, and
 * chapter_12/exercise_12.html are deliberately NOT in this map. Every URL
 * this button can build is "github.com/<repo>/blob/main/<path>" --
 * fetched live from the PUBLIC "main" branch, never from this local/
 * feature branch. The JupyterLite migrations live only on feature
 * branches (unmerged, unpushed), so that button would open the OLD,
 * pre-migration notebook -- and once the repository goes private (see
 * WPs' course-privacy constraint), the same URL pattern stops working for
 * every chapter. Each migrated exercise's transition page (see
 * scripts/generate_exercise_01_transition_page.py,
 * scripts/generate_exercise_02_transition_page.py,
 * scripts/generate_exercise_03_transition_page.py,
 * scripts/generate_exercise_04_transition_page.py,
 * scripts/generate_exercise_05_transition_page.py,
 * scripts/generate_exercise_06_transition_page.py,
 * scripts/generate_exercise_07_transition_page.py,
 * scripts/generate_exercise_08_transition_page.py,
 * scripts/generate_exercise_09_transition_page.py,
 * scripts/generate_exercise_12_transition_page.py) instead links the
 * student straight to a same-origin download, with plain "open it in Colab"
 * instructions, so it does not depend on this repository's visibility or
 * branch state at all.
 *
 * chapter_10/placeholder.html and (since WP73,
 * WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md)
 * chapter_11/exercise_11.html are Colab/local-only download pages whose
 * own body already carries an explicit download + "open in Colab" link,
 * so they are intentionally omitted from this map too, same as the
 * migrated exercises' transition pages -- never because they lack a
 * portable notebook.
 */
(function () {
  "use strict";

  var REPO = "yoavmp/ml-neuro-tutorials";
  var BRANCH = "main";

  // path (as it appears in the page URL, without a leading slash) -> portable
  // notebook path relative to the repository root.
  //
  // chapter_01 through chapter_09, and chapter_12, are intentionally
  // omitted -- see the file header comment. The titled Colab/local-only
  // download pages at chapter_10/placeholder.html and
  // chapter_11/exercise_11.html carry their own download + Colab link
  // already and are also intentionally omitted, by the same unmapped-page
  // rule.
  var PAGE_TO_PORTABLE = {};

  function portableFor(pathname) {
    for (var page in PAGE_TO_PORTABLE) {
      if (pathname.indexOf(page) !== -1) {
        return PAGE_TO_PORTABLE[page];
      }
    }
    return null;
  }

  function colabUrl(portablePath) {
    return (
      "https://colab.research.google.com/github/" +
      REPO +
      "/blob/" +
      BRANCH +
      "/" +
      portablePath
    );
  }

  function init() {
    var portable = portableFor(window.location.pathname);
    if (!portable) {
      return;
    }
    var host = document.querySelector(".header-article-items__end .article-header-buttons");
    if (!host || host.querySelector('[data-testid="colab-launch-button"]')) {
      return;
    }

    var wrap = document.createElement("div");
    wrap.className = "dropdown-launch-button";

    var link = document.createElement("a");
    link.href = colabUrl(portable);
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.className = "btn btn-sm";
    link.title = "Open the portable notebook in Colab";
    link.setAttribute("aria-label", "Open the portable notebook in Colab");
    link.setAttribute("data-testid", "colab-launch-button");
    link.setAttribute("data-bs-placement", "bottom");
    link.setAttribute("data-bs-toggle", "tooltip");
    link.innerHTML =
      '<i class="fas fa-rocket" aria-hidden="true"></i> ' +
      '<span class="colab-launch-label">Colab</span>';

    wrap.appendChild(link);
    // Placed before the source/download dropdowns so it reads left-to-right as
    // "run it" (Colab) then "get it" (source / download), and is first in tab
    // order among the header-article buttons.
    host.insertBefore(wrap, host.firstChild);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
