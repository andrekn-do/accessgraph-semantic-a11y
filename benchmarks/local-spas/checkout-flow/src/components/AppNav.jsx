import { NAV_ITEMS } from "../utils/routes.js";

export function AppNav({ currentPath, onNavigate }) {
  return (
    <nav className="app-nav" aria-label="Checkout routes">
      <ul>
        {NAV_ITEMS.map((item) => {
          const isCurrent = currentPath === item.path;

          return (
            <li key={item.id}>
              <a
                className={isCurrent ? "nav-link active" : "nav-link"}
                href={item.path}
                aria-current={isCurrent ? "page" : undefined}
                data-testid={item.testId}
                onClick={(event) => {
                  event.preventDefault();
                  onNavigate(item.path);
                }}
              >
                {item.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
