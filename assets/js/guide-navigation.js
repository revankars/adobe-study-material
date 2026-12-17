document.addEventListener("DOMContentLoaded", () => {
  if (window.self !== window.top) return;

  const toolbar = document.createElement("div");
  toolbar.className = "standalone-guide-toolbar";
  toolbar.innerHTML = `
    <a href="index.html">Study Portal home</a>
    <form action="index.html" method="get" role="search">
      <label for="standalone-guide-search">Search study material</label>
      <input id="standalone-guide-search" name="q" type="search" placeholder="Search guides and questions" required>
      <button type="submit">Search</button>
    </form>`;
  document.body.prepend(toolbar);
});
