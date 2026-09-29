import { NAV_ITEMS } from "../utils/routes.js";
import {
  CHECKOUT_LANDMARK_TARGETS,
  getLandmarkAccessibleNameOverride,
} from "../benchmark/effects/landmarkEffects.js";
import {
  getLinkAccessibleNameOverride,
  getLinkTextOverride,
} from "../benchmark/effects/linkEffects.js";

export function AppNav({
  currentPath,
  landmarkEffects = {},
  linkEffects = {},
  navCopy = {},
  onNavigate,
}) {
  const navAccessibleName =
    getLandmarkAccessibleNameOverride(
      landmarkEffects,
      CHECKOUT_LANDMARK_TARGETS.navigationRoutes,
    ) ??
    navCopy.ariaLabel ??
    "Checkout routes";

  return (
    <nav className="app-nav" aria-label={navAccessibleName}>
      <ul>
        {NAV_ITEMS.map((item) => {
          const isCurrent = currentPath === item.path;
          const accessibleName = getLinkAccessibleNameOverride(
            linkEffects,
            item.subjectId,
          );
          const label =
            getLinkTextOverride(linkEffects, item.subjectId) ??
            navCopy[item.id] ??
            item.label;

          return (
            <li key={item.id}>
              <a
                className={isCurrent ? "nav-link active" : "nav-link"}
                href={item.path}
                aria-current={isCurrent ? "page" : undefined}
                aria-label={accessibleName}
                data-testid={item.testId}
                onClick={(event) => {
                  event.preventDefault();
                  onNavigate(item.path);
                }}
              >
                {label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
