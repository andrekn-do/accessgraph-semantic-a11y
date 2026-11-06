import { useEffect, useRef, useState } from "react";
import { getFinanceEffect } from "../benchmark/effects.js";
import { FINANCE_SUBJECTS } from "../benchmark/subjects.js";
import {
  STATEMENT_DOWNLOADS,
  STATEMENT_MONTHS,
  STATEMENT_SUMMARY,
} from "../data/fixtures.js";

const S = FINANCE_SUBJECTS.statements;
const SUMMARY_ROWS = [
  ["everyday", "Everyday account"],
  ["savings", "Savings account"],
];
const CELL_SUBJECTS = {
  "everyday-jan-in": S.everydayJanuaryIn,
  "everyday-mar-in": S.everydayMarchIn,
  "savings-feb-out": S.savingsFebruaryOut,
};
const CLEAN_MENU_ITEMS = ["PDF", "CSV"];
// Download formats offered by the menu: accessible name, test ID and file.
const MENU_FORMATS = {
  PDF: { name: "Download as PDF", testId: "download-menu-pdf", file: "/statements/2026-04.pdf" },
  CSV: { name: "Download as CSV", testId: "download-menu-csv", file: "/statements/2026-04.csv" },
};

export function StatementsPage({ benchmarkEffects }) {
  const effect = (subject, property, cleanValue) =>
    getFinanceEffect(benchmarkEffects, subject.id, property, cleanValue);
  const columnGroupSpans = effect(S.columnGroups, "spans", [2, 2, 2]);

  function cellHeaders(rowKey, month, direction) {
    const clean = `h-${rowKey} h-${month} h-${month}-${direction}`;
    const subject = CELL_SUBJECTS[`${rowKey}-${month}-${direction}`];
    return subject ? effect(subject, "headerIds", clean) : clean;
  }

  return (
    <div className="page statements-page">
      <h1 tabIndex={-1}>Statements</h1>

      <section aria-labelledby="summary-heading">
        <h2 id="summary-heading">Statement summary</h2>
        <table className="summary-table" data-testid={S.summaryTable.testId}>
          <caption>Money in and money out per account, January to March 2026, in euros</caption>
          <colgroup span={1} />
          {columnGroupSpans.map((span, index) => (
            <colgroup key={index} span={span} />
          ))}
          <thead>
            <tr>
              <td />
              {STATEMENT_MONTHS.map((month) => (
                <th key={month.key} id={`h-${month.key}`} scope="colgroup" colSpan={2}>
                  {month.name}
                </th>
              ))}
            </tr>
            <tr>
              <th id="h-account" scope="col">Account</th>
              {STATEMENT_MONTHS.flatMap((month) => [
                <th key={`${month.key}-in`} id={`h-${month.key}-in`} scope="col">Money in</th>,
                <th key={`${month.key}-out`} id={`h-${month.key}-out`} scope="col">Money out</th>,
              ])}
            </tr>
          </thead>
          <tbody>
            {SUMMARY_ROWS.map(([rowKey, label]) => (
              <tr key={rowKey}>
                <th id={`h-${rowKey}`} scope="row">{label}</th>
                {STATEMENT_MONTHS.flatMap((month) =>
                  ["in", "out"].map((direction) => (
                    <td
                      key={`${month.key}-${direction}`}
                      headers={cellHeaders(rowKey, month.key, direction)}
                      data-testid={`summary-${rowKey}-${month.key}-${direction}`}
                    >
                      {STATEMENT_SUMMARY[rowKey][month.key][direction]}
                    </td>
                  )),
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section aria-labelledby="downloads-heading">
        <h2 id="downloads-heading">Monthly statements</h2>
        <ul className="download-list">
          {STATEMENT_DOWNLOADS.map((item) => {
            const cleanHref = `/statements/2026-${item.number}.pdf`;
            const href = item.number === "03" ? effect(S.marchDownload, "href", cleanHref) : cleanHref;
            return (
              <li key={item.number}>
                <a href={href} data-testid={`download-2026-${item.number}`}>
                  Download {item.month} 2026 statement (PDF)
                </a>
              </li>
            );
          })}
        </ul>
      </section>

      <section aria-labelledby="latest-heading">
        <h2 id="latest-heading">Latest statement: April 2026</h2>
        <DownloadMenu
          items={effect(S.downloadMenu, "menuItems", CLEAN_MENU_ITEMS)}
          pdfItemName={effect(S.pdfMenuItem, "accessibleName", MENU_FORMATS.PDF.name)}
        />
      </section>
    </div>
  );
}

function DownloadMenu({ items, pdfItemName }) {
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState("");
  const buttonRef = useRef(null);
  const itemRefs = useRef([]);
  const [focusIndex, setFocusIndex] = useState(-1);

  useEffect(() => {
    if (open && focusIndex >= 0) {
      itemRefs.current[focusIndex]?.focus();
    }
  }, [open, focusIndex]);

  function openMenu(index = 0) {
    setOpen(true);
    setFocusIndex(index);
  }

  function closeMenu({ returnFocus = true } = {}) {
    setOpen(false);
    setFocusIndex(-1);
    if (returnFocus) {
      buttonRef.current?.focus();
    }
  }

  function choose(item) {
    const format = MENU_FORMATS[item];
    if (format) {
      const link = document.createElement("a");
      link.href = format.file;
      link.download = format.file.split("/").pop();
      link.click();
      setStatus(`Downloading the April 2026 statement as ${item}.`);
    } else {
      setStatus(`${item} selected for the April 2026 statement.`);
    }
    closeMenu();
  }

  function handleMenuKeyDown(event) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setFocusIndex((index) => (index + 1) % items.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setFocusIndex((index) => (index - 1 + items.length) % items.length);
    } else if (event.key === "Home") {
      event.preventDefault();
      setFocusIndex(0);
    } else if (event.key === "End") {
      event.preventDefault();
      setFocusIndex(items.length - 1);
    } else if (event.key === "Escape") {
      event.preventDefault();
      closeMenu();
    } else if (event.key === "Tab") {
      closeMenu({ returnFocus: false });
    }
  }

  return (
    <div className="menu-wrapper">
      <button
        type="button"
        ref={buttonRef}
        id="download-statement-button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls="download-statement-menu"
        onClick={() => (open ? closeMenu() : openMenu(0))}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") {
            event.preventDefault();
            openMenu(0);
          } else if (event.key === "ArrowUp") {
            event.preventDefault();
            openMenu(items.length - 1);
          }
        }}
        data-testid={S.downloadMenu.testId}
      >
        Download statement
      </button>
      <ul
        id="download-statement-menu"
        role="menu"
        aria-labelledby="download-statement-button"
        hidden={!open}
        onKeyDown={handleMenuKeyDown}
        data-testid="download-statement-menu"
      >
        {items.map((item, index) => (
          <li
            key={item}
            role="menuitem"
            aria-label={item === "PDF" ? pdfItemName : MENU_FORMATS[item]?.name}
            data-testid={MENU_FORMATS[item]?.testId}
            tabIndex={-1}
            ref={(node) => {
              itemRefs.current[index] = node;
            }}
            onClick={() => choose(item)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                choose(item);
              }
            }}
          >
            {item}
          </li>
        ))}
      </ul>
      <p role="status" data-testid="download-status">{status}</p>
    </div>
  );
}
