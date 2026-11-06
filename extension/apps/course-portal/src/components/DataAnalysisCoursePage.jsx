import { useEffect, useRef, useState } from "react";
import { useCourseEffect } from "../benchmark/effects.js";
import { COURSE_SUBJECTS } from "../benchmark/subjects.js";
import {
  ASSESSMENT_CRITERIA,
  COURSE_SCHEDULE,
  LESSONS,
  OFFLINE_LESSONS_INITIAL,
  lessonLabel,
} from "../data/content.js";
import { AppLink } from "./AppLink.jsx";

const T = COURSE_SUBJECTS.course;

export function DataAnalysisCoursePage({ onNavigate, enrolled, onLeave }) {
  const portraitAlt = useCourseEffect(T.portrait, "alt", "Portrait of Maya Ortiz");
  const assessmentHref = useCourseEffect(T.tocAssessment, "href", "#assessment");
  const scheduleHref = useCourseEffect(T.tocSchedule, "href", "#schedule");
  const [dialogOpen, setDialogOpen] = useState(false);
  const leaveButtonRef = useRef(null);

  function closeDialog() {
    setDialogOpen(false);
    window.setTimeout(() => leaveButtonRef.current?.focus(), 0);
  }

  return (
    <>
      <nav aria-label="Breadcrumb" className="breadcrumb">
        <ol>
          <li>
            <AppLink to="/catalog" onNavigate={onNavigate}>Catalogue</AppLink>
          </li>
          <li>
            <span aria-current="page">Data Analysis Basics</span>
          </li>
        </ol>
      </nav>
      <h1 tabIndex={-1}>Data Analysis Basics</h1>
      <p className="lead">
        Read charts, summarise data and build your first analysis in four short lessons. Starts 7 September 2026.
      </p>

      <figure className="instructor">
        <img
          src="/images/instructor-maya-ortiz.svg"
          alt={portraitAlt}
          width="160"
          height="160"
          data-testid={T.portrait.testId}
        />
        <figcaption>Maya Ortiz, Lead instructor</figcaption>
      </figure>

      <nav aria-label="On this page" className="toc">
        <ul>
          <li>
            <a href={assessmentHref} data-testid={T.tocAssessment.testId}>Assessment criteria</a>
          </li>
          <li>
            <a href={scheduleHref} data-testid={T.tocSchedule.testId}>Course schedule</a>
          </li>
        </ul>
      </nav>

      <section id="assessment" aria-labelledby="assessment-heading">
        <h2 id="assessment-heading">Assessment criteria</h2>
        <ul>
          {ASSESSMENT_CRITERIA.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section id="schedule" aria-labelledby="schedule-heading">
        <h2 id="schedule-heading">Course schedule</h2>
        <ul>
          {COURSE_SCHEDULE.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="lessons-heading">
        <h2 id="lessons-heading">Lessons</h2>
        <ol className="lesson-links">
          {LESSONS.map((lesson) => (
            <li key={lesson.number}>
              <AppLink to={lesson.path} onNavigate={onNavigate}>{lessonLabel(lesson)}</AppLink>
            </li>
          ))}
        </ol>
        <OfflineDownloads />
      </section>

      <section aria-labelledby="enrollment-heading">
        <h2 id="enrollment-heading">Your enrollment</h2>
        {enrolled ? (
          <>
            <p>You are enrolled in this course.</p>
            <button
              ref={leaveButtonRef}
              type="button"
              data-testid={T.leaveButton.testId}
              onClick={() => setDialogOpen(true)}
            >
              Leave course
            </button>
          </>
        ) : (
          <p>
            You are not enrolled in this course. <AppLink to="/enroll" onNavigate={onNavigate}>Enroll again</AppLink>
          </p>
        )}
      </section>

      {dialogOpen ? <LeaveCourseDialog onCancel={closeDialog} onLeave={onLeave} /> : null}
    </>
  );
}

function OfflineDownloads() {
  const [selected, setSelected] = useState(() => ({ ...OFFLINE_LESSONS_INITIAL }));
  const selectedCount = LESSONS.filter((lesson) => selected[lesson.number]).length;
  const computedState =
    selectedCount === 0 ? "false" : selectedCount === LESSONS.length ? "true" : "mixed";
  const ariaChecked = useCourseEffect(T.selectAllDownloads, "ariaChecked", computedState);

  function toggleAll() {
    const nextValue = computedState !== "true";
    setSelected(Object.fromEntries(LESSONS.map((lesson) => [lesson.number, nextValue])));
  }

  return (
    <fieldset className="downloads">
      <legend>Download lessons for offline use</legend>
      <div
        role="checkbox"
        tabIndex={0}
        aria-checked={ariaChecked}
        className={`tri-checkbox tri-${computedState}`}
        data-testid={T.selectAllDownloads.testId}
        onClick={toggleAll}
        onKeyDown={(event) => {
          if (event.key === " ") {
            event.preventDefault();
            toggleAll();
          }
        }}
      >
        <span className="tri-box" aria-hidden="true" />
        Select all lessons
      </div>
      <ul className="download-list">
        {LESSONS.map((lesson) => (
          <li key={lesson.number}>
            <input
              type="checkbox"
              id={`download-lesson-${lesson.number}`}
              checked={Boolean(selected[lesson.number])}
              onChange={(event) =>
                setSelected((current) => ({ ...current, [lesson.number]: event.target.checked }))
              }
            />
            <label htmlFor={`download-lesson-${lesson.number}`}>{lessonLabel(lesson)}</label>
          </li>
        ))}
      </ul>
      <p className="downloads-summary">
        {selectedCount} of {LESSONS.length} lessons selected for download.
      </p>
    </fieldset>
  );
}

function LeaveCourseDialog({ onCancel, onLeave }) {
  const heading = useCourseEffect(T.leaveDialogHeading, "text", "Leave this course?");
  const cancelAction = useCourseEffect(T.leaveDialogCancel, "activationAction", "close");
  const firstButtonRef = useRef(null);

  useEffect(() => {
    firstButtonRef.current?.focus();
  }, []);

  function runAction(action) {
    if (action === "leave") {
      onLeave();
    } else {
      onCancel();
    }
  }

  return (
    <div className="dialog-backdrop">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="leave-dialog-heading"
        aria-describedby="leave-dialog-description"
        className="dialog"
        data-testid={T.leaveDialog.testId}
        onKeyDown={(event) => {
          if (event.key === "Escape") onCancel();
        }}
      >
        <h2 id="leave-dialog-heading" data-testid={T.leaveDialogHeading.testId}>
          {heading}
        </h2>
        <p id="leave-dialog-description">
          You will lose access to the lessons, grades and offline downloads of Data Analysis Basics.
        </p>
        <div className="dialog-actions">
          <button
            type="button"
            data-testid={T.leaveDialogConfirm.testId}
            onClick={() => runAction("leave")}
          >
            Leave
          </button>
          <button
            ref={firstButtonRef}
            type="button"
            data-testid={T.leaveDialogCancel.testId}
            onClick={() => runAction(cancelAction)}
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
