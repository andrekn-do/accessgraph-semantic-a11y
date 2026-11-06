import { useEffect, useMemo, useRef, useState } from "react";
import {
  CourseEffectsContext,
  getCourseEffect,
  resolveCourseEffects,
  useCourseEffect,
} from "./benchmark/effects.js";
import { resolveCourseProfile } from "./benchmark/profiles.js";
import { COURSE_SUBJECTS } from "./benchmark/subjects.js";
import { AppLink } from "./components/AppLink.jsx";
import { CatalogPage } from "./components/CatalogPage.jsx";
import { DataAnalysisCoursePage } from "./components/DataAnalysisCoursePage.jsx";
import { EnrollPage } from "./components/EnrollPage.jsx";
import { GradesPage } from "./components/GradesPage.jsx";
import { HelpPage } from "./components/HelpPage.jsx";
import { LessonPage } from "./components/LessonPage.jsx";
import { MyCoursesPage } from "./components/MyCoursesPage.jsx";
import { SpanishCoursePage, SpanishIntroPage } from "./components/SpanishPages.jsx";
import { StatisticsCoursePage } from "./components/StatisticsCoursePage.jsx";
import { GRADEBOOK, LESSONS, SITE_NAME, lessonLabel } from "./data/content.js";

const P = COURSE_SUBJECTS.page;

const ROUTES = Object.freeze({
  "/catalog": { id: "catalog", subject: P.catalog, title: "Course catalogue" },
  "/my-courses": { id: "my-courses", subject: P.myCourses, title: "My courses" },
  "/course/data-analysis": { id: "course-data-analysis", subject: P.dataAnalysis, title: "Data Analysis Basics" },
  "/course/data-analysis/lesson-1": { id: "lesson-1", subject: P.lesson1, title: lessonLabel(LESSONS[0]), lesson: 1 },
  "/course/data-analysis/lesson-2": { id: "lesson-2", subject: P.lesson2, title: lessonLabel(LESSONS[1]), lesson: 2 },
  "/course/data-analysis/lesson-3": { id: "lesson-3", subject: P.lesson3, title: lessonLabel(LESSONS[2]), lesson: 3 },
  "/course/data-analysis/lesson-4": { id: "lesson-4", subject: P.lesson4, title: lessonLabel(LESSONS[3]), lesson: 4 },
  "/course/statistics": { id: "course-statistics", subject: P.statistics, title: "Statistics for Research" },
  "/course/spanish": { id: "course-spanish", subject: P.spanish, title: "Conversational Spanish" },
  "/course/spanish/intro": { id: "course-spanish-intro", subject: P.spanishIntro, title: "Introducción al curso", lang: "es" },
  "/grades": { id: "grades", subject: P.grades, title: "Grades" },
  "/enroll": { id: "enroll", subject: P.enroll, title: "Enroll" },
  "/help": { id: "help", subject: P.help, title: "Help" },
});

const DEFAULT_ROUTE = "/catalog";

const MAIN_NAV = Object.freeze([
  { path: "/catalog", label: "Catalogue" },
  { path: "/my-courses", label: "My courses" },
  { path: "/grades", label: "Grades" },
  { path: "/enroll", label: "Enroll" },
  { path: "/help", label: "Help" },
]);

function normalizePath(pathname) {
  const trimmed = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
  return Object.prototype.hasOwnProperty.call(ROUTES, trimmed) ? trimmed : DEFAULT_ROUTE;
}

function getInitialPath() {
  const path = normalizePath(window.location.pathname);
  if (path !== window.location.pathname) {
    window.history.replaceState({}, "", path);
  }
  return path;
}

export default function App() {
  const [path, setPath] = useState(getInitialPath);
  const [term, setTerm] = useState("autumn");
  const [enrolledCourseIds, setEnrolledCourseIds] = useState(["data-analysis", "statistics"]);
  const [completedLessons, setCompletedLessons] = useState([]);
  const [statusMessage, setStatusMessage] = useState("");
  const hasMountedRef = useRef(false);
  const benchmarkEffects = useMemo(() => resolveCourseEffects(resolveCourseProfile()), []);

  const route = ROUTES[path];
  const cleanLang = route.lang ?? "en";
  const documentLanguage = getCourseEffect(benchmarkEffects, route.subject, "lang", cleanLang);
  const declaresLanguage = getCourseEffect(benchmarkEffects, route.subject, "declaresLanguage", true);
  const declaresTitle = getCourseEffect(benchmarkEffects, route.subject, "declaresTitle", true);
  const documentTitle = getDocumentTitle(benchmarkEffects, route, term);

  useEffect(() => {
    function handlePopState() {
      setPath(normalizePath(window.location.pathname));
      setStatusMessage("");
    }
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  useEffect(() => {
    if (declaresTitle) {
      document.title = documentTitle;
    }
    if (declaresLanguage) {
      document.documentElement.lang = documentLanguage;
    }
  }, [declaresLanguage, declaresTitle, documentLanguage, documentTitle]);

  useEffect(() => {
    if (!hasMountedRef.current) {
      hasMountedRef.current = true;
      return;
    }
    window.scrollTo(0, 0);
    document.querySelector("main h1")?.focus({ preventScroll: true });
  }, [path]);

  function navigate(nextPath, { status = "" } = {}) {
    const [pathPart, fragment = ""] = nextPath.split("#");
    const normalized = normalizePath(pathPart);
    window.history.pushState({}, "", fragment ? `${normalized}#${fragment}` : normalized);
    setPath(normalized);
    setStatusMessage(status);
    if (fragment) {
      window.setTimeout(() => document.getElementById(fragment)?.scrollIntoView({ block: "start" }), 0);
    }
  }

  function leaveCourse(courseId) {
    setEnrolledCourseIds((ids) => ids.filter((id) => id !== courseId));
    navigate("/my-courses", { status: "You left Data Analysis Basics." });
  }

  function completeLesson(lessonNumber) {
    setCompletedLessons((items) => (items.includes(lessonNumber) ? items : [...items, lessonNumber]));
    setStatusMessage(`Lesson ${lessonNumber} marked complete.`);
  }

  const chromeLang = cleanLang === "en" ? undefined : "en";

  return (
    <CourseEffectsContext.Provider value={benchmarkEffects}>
      <div className="app-shell" data-testid="course-portal-app">
        <SkipLink />
        <header className="site-header" lang={chromeLang}>
          <p className="site-name">
            <AppLink to="/catalog" onNavigate={navigate}>{SITE_NAME}</AppLink>
          </p>
          <nav aria-label="Main" className="main-nav">
            <ul>
              {MAIN_NAV.map((item) => (
                <li key={item.path}>
                  <AppLink
                    to={item.path}
                    onNavigate={navigate}
                    aria-current={path === item.path ? "page" : undefined}
                  >
                    {item.label}
                  </AppLink>
                </li>
              ))}
            </ul>
          </nav>
        </header>

        <main id="main-content" tabIndex={-1} className="site-main">
          <div data-testid={route.subject.testId} className={`route route-${route.id}`}>
            {renderRoute(route, {
              navigate,
              term,
              setTerm,
              enrolledCourseIds,
              leaveCourse,
              completedLessons,
              completeLesson,
            })}
          </div>
        </main>

        <div role="status" aria-live="polite" className="status-region" data-testid="status-region">
          {statusMessage}
        </div>

        <footer id="site-footer" data-testid="site-footer" className="site-footer" lang={chromeLang}>
          <p>© 2026 {SITE_NAME}. Courses, people and data on this site are fictional.</p>
        </footer>
      </div>
    </CourseEffectsContext.Provider>
  );
}

function SkipLink() {
  const subject = COURSE_SUBJECTS.shell.skipLink;
  const href = useCourseEffect(subject, "href", "#main-content");
  return (
    <a className="skip-link" href={href} data-testid={subject.testId}>
      Skip to main content
    </a>
  );
}

function getDocumentTitle(effects, route, term) {
  if (route.id === "grades") {
    const termSubject = term === "spring" ? COURSE_SUBJECTS.grades.termSpring : COURSE_SUBJECTS.grades.termAutumn;
    const cleanTitle = `Grades - ${GRADEBOOK[term].label} | ${SITE_NAME}`;
    return getCourseEffect(effects, termSubject, "title", cleanTitle);
  }
  return getCourseEffect(effects, route.subject, "title", `${route.title} | ${SITE_NAME}`);
}

function renderRoute(route, props) {
  const { navigate } = props;
  switch (route.id) {
    case "catalog":
      return <CatalogPage onNavigate={navigate} />;
    case "my-courses":
      return <MyCoursesPage onNavigate={navigate} enrolledCourseIds={props.enrolledCourseIds} />;
    case "course-data-analysis":
      return (
        <DataAnalysisCoursePage
          onNavigate={navigate}
          enrolled={props.enrolledCourseIds.includes("data-analysis")}
          onLeave={() => props.leaveCourse("data-analysis")}
        />
      );
    case "lesson-1":
    case "lesson-2":
    case "lesson-3":
    case "lesson-4":
      return (
        <LessonPage
          lessonNumber={route.lesson}
          onNavigate={navigate}
          completedLessons={props.completedLessons}
          onComplete={props.completeLesson}
        />
      );
    case "course-statistics":
      return <StatisticsCoursePage onNavigate={navigate} />;
    case "course-spanish":
      return <SpanishCoursePage onNavigate={navigate} />;
    case "course-spanish-intro":
      return <SpanishIntroPage onNavigate={navigate} />;
    case "grades":
      return <GradesPage term={props.term} onTermChange={props.setTerm} />;
    case "enroll":
      return <EnrollPage onNavigate={navigate} />;
    case "help":
      return <HelpPage />;
    default:
      return null;
  }
}
