const CATEGORY_TITLES = {
  bagels: "Bagels",
  spreads: "Spreads and toppings",
  drinks: "Drinks",
};

function categoryTitle(category) {
  return CATEGORY_TITLES[category] ?? category.charAt(0).toUpperCase() + category.slice(1);
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function getJson(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
  return response.json();
}

function renderMenu(container, menu) {
  const price = new Intl.NumberFormat("en-US", { style: "currency", currency: menu.currency });

  const groups = new Map();
  for (const item of menu.items) {
    if (!groups.has(item.category)) groups.set(item.category, []);
    groups.get(item.category).push(item);
  }

  const fragment = document.createDocumentFragment();
  for (const [category, items] of groups) {
    const group = element("section", "menu__group");
    group.append(element("h3", "menu__category", categoryTitle(category)));

    const list = element("ul", "menu__list");
    for (const item of items) {
      const row = element("li", "menu__item");
      const line = element("p", "menu__line");
      line.append(
        element("span", "menu__name", item.name),
        element("span", "menu__dots"),
        element("span", "menu__price", price.format(Number(item.price))),
      );
      row.append(line);
      if (item.description) row.append(element("p", "menu__description", item.description));
      list.append(row);
    }
    group.append(list);
    fragment.append(group);
  }
  container.replaceChildren(fragment);
}

async function loadMenu() {
  const container = document.querySelector("[data-menu]");
  try {
    renderMenu(container, await getJson("/api/menu"));
  } catch (error) {
    console.warn("Menu not loaded:", error);
    container.replaceChildren(
      element("p", "menu__status", "The menu couldn't be loaded. Refresh the page to try again."),
    );
  }
}

async function loadVersion() {
  const line = document.querySelector("[data-version]");
  try {
    const version = await getJson("/api/version");
    line.textContent =
      `Running on ${version.environment}, commit ${version.commit}, image ${version.image_tag}.`;
    line.hidden = false;
  } catch {
    line.hidden = true;
  }
}

loadMenu();
loadVersion();
