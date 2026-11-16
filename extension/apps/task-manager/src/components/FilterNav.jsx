import { FILTERS } from "../utils/routes.js";

export function FilterNav({
  ariaLabel = "Task filters",
  ariaLabelsByFilterId = {},
  labelsByFilterId = {},
  tabIndexesByFilterId = {},
  currentPath,
  onNavigate,
}) {
  return (
    <nav className="filter-nav" aria-label={ariaLabel} data-testid="filter-nav">
      <ul>
        {FILTERS.map((filter) => {
          const isCurrent = filter.path === currentPath;

          return (
            <li key={filter.id}>
              <a
                href={filter.path}
                aria-label={ariaLabelsByFilterId[filter.id]}
                aria-current={isCurrent ? "page" : undefined}
                tabIndex={tabIndexesByFilterId[filter.id]}
                className={isCurrent ? "filter-link active" : "filter-link"}
                data-testid={filter.testId}
                onClick={(event) => {
                  event.preventDefault();
                  onNavigate(filter.path);
                }}
              >
                {labelsByFilterId[filter.id] ?? filter.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
