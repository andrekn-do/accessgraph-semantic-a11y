import { useEffect, useMemo, useRef, useState } from "react";
import { AppHeader } from "./components/AppHeader.jsx";
import { DetailsPage } from "./components/DetailsPage.jsx";
import { ReviewPage } from "./components/ReviewPage.jsx";
import { SchedulePage } from "./components/SchedulePage.jsx";
import { ServiceSelectionPage } from "./components/ServiceSelectionPage.jsx";
import { StatusRegion } from "./components/StatusRegion.jsx";
import {
  ALTERNATE_FIXTURE_DATE,
  FIXTURE_DATE,
  SERVICES,
} from "./data/fixtures.js";
import {
  getAvailabilityForDate,
  getServiceById,
  isAvailableSlot,
  isSupportedFixtureDate,
} from "./state/bookingStore.js";
import { BOOKING_ROUTES, getRouteId, normalizeRoute } from "./utils/routes.js";

const SCHEDULE_GUARD_MESSAGE = "Select a service before choosing a schedule.";
const DETAILS_SERVICE_GUARD_MESSAGE =
  "Select a service before entering booking details.";
const DETAILS_SCHEDULE_GUARD_MESSAGE =
  "Choose a date and available time before entering booking details.";
const REVIEW_SERVICE_GUARD_MESSAGE =
  "Select a service before reviewing the appointment.";
const REVIEW_SCHEDULE_GUARD_MESSAGE =
  "Choose a date and available time before reviewing the appointment.";
const REVIEW_DETAILS_GUARD_MESSAGE =
  "Enter booking details before reviewing the appointment.";
const SLOT_CLEARED_STATUS = "Selected time cleared because the date changed.";

function getInitialAppState() {
  const normalizedPath = normalizeRoute(window.location.pathname);
  const isUnknownPath = window.location.pathname !== normalizedPath;
  const initialGuard = getRouteGuard(normalizedPath, {
    selectedServiceId: null,
    selectedDate: "",
    selectedSlotTime: null,
    submittedCustomerDetails: null,
  });

  if (isUnknownPath || initialGuard) {
    window.history.replaceState(
      {},
      "",
      initialGuard?.path ?? BOOKING_ROUTES.services,
    );
  }

  return {
    currentPath: initialGuard?.path ?? BOOKING_ROUTES.services,
    selectedServiceId: null,
    selectedDate: "",
    selectedSlotTime: null,
    submittedCustomerDetails: null,
    statusMessage: initialGuard?.message ?? "",
  };
}

export default function App() {
  const [appState, setAppState] = useState(getInitialAppState);
  const routeHeadingRef = useRef(null);
  const hasMountedRef = useRef(false);

  const routeId = getRouteId(appState.currentPath);
  const pageTitle = getPageTitle(routeId);
  const documentTitle = `${pageTitle} | Booking Scheduler Benchmark`;
  const selectedService = useMemo(
    () => getServiceById(appState.selectedServiceId),
    [appState.selectedServiceId],
  );
  const slots = useMemo(
    () => getAvailabilityForDate(appState.selectedDate),
    [appState.selectedDate],
  );
  const hasSelectedBooking = hasCompleteBookingSelection(appState);

  useEffect(() => {
    function handlePopState() {
      const nextPath = normalizeRoute(window.location.pathname);

      setAppState((currentState) => {
        const guard = getRouteGuard(nextPath, currentState);

        if (guard) {
          window.history.replaceState({}, "", guard.path);
          return {
            ...currentState,
            currentPath: guard.path,
            statusMessage: guard.message,
          };
        }

        if (window.location.pathname !== nextPath) {
          window.history.replaceState({}, "", nextPath);
        }

        return {
          ...currentState,
          currentPath: nextPath,
          statusMessage: "",
        };
      });
    }

    window.addEventListener("popstate", handlePopState);

    return () => {
      window.removeEventListener("popstate", handlePopState);
    };
  }, []);

  useEffect(() => {
    document.title = documentTitle;
    document.documentElement.lang = "en";

    if (!hasMountedRef.current) {
      hasMountedRef.current = true;
      return;
    }

    window.setTimeout(() => {
      routeHeadingRef.current?.focus({ preventScroll: true });
    }, 0);
  }, [documentTitle]);

  function navigateTo(path, { replace = false, statusMessage = "" } = {}) {
    const nextPath = normalizeRoute(path);

    if (replace) {
      window.history.replaceState({}, "", nextPath);
    } else {
      window.history.pushState({}, "", nextPath);
    }

    setAppState((currentState) => ({
      ...currentState,
      currentPath: nextPath,
      statusMessage,
    }));
  }

  function handleSelectService(serviceId) {
    const service = getServiceById(serviceId);

    setAppState((currentState) => ({
      ...currentState,
      selectedServiceId: serviceId,
      selectedDate: "",
      selectedSlotTime: null,
      submittedCustomerDetails: null,
      statusMessage: service ? `${service.name} selected.` : "",
    }));
  }

  function handleContinueToSchedule() {
    if (!appState.selectedServiceId) {
      return;
    }

    navigateTo(BOOKING_ROUTES.schedule, {
      statusMessage: "Choose a supported fixture date to view appointment times.",
    });
  }

  function handleDateChange(nextDate) {
    setAppState((currentState) => {
      const clearedSelectedSlot =
        Boolean(currentState.selectedSlotTime) &&
        currentState.selectedDate !== nextDate;

      return {
        ...currentState,
        selectedDate: nextDate,
        selectedSlotTime: null,
        submittedCustomerDetails: null,
        statusMessage: getDateChangeStatus(nextDate, { clearedSelectedSlot }),
      };
    });
  }

  function handleSelectSlot(slotTime) {
    if (!isAvailableSlot(appState.selectedDate, slotTime)) {
      return;
    }

    setAppState((currentState) => ({
      ...currentState,
      selectedSlotTime: slotTime,
      submittedCustomerDetails: null,
      statusMessage: `${slotTime} selected for ${selectedService?.name ?? "the service"}.`,
    }));
  }

  function handleContinueToDetails() {
    if (!hasCompleteBookingSelection(appState)) {
      return;
    }

    navigateTo(BOOKING_ROUTES.details, {
      statusMessage: "Enter booking details for the selected appointment.",
    });
  }

  function handleValidDetails(submittedCustomerDetails) {
    setAppState((currentState) => ({
      ...currentState,
      submittedCustomerDetails,
      statusMessage: "",
    }));
    navigateTo(BOOKING_ROUTES.review);
  }

  return (
    <div className="app-shell" data-testid="booking-scheduler-app">
      <AppHeader />

      <main className="main-content" data-testid={`route-${routeId}`}>
        <div className="route-heading">
          <h1 ref={routeHeadingRef} tabIndex="-1">
            {pageTitle}
          </h1>
          <p>{getRouteSummary(routeId)}</p>
        </div>

        {routeId === "review" &&
        selectedService &&
        hasSelectedBooking &&
        appState.submittedCustomerDetails ? (
          <ReviewPage
            selectedService={selectedService}
            selectedDate={appState.selectedDate}
            selectedSlotTime={appState.selectedSlotTime}
            submittedCustomerDetails={appState.submittedCustomerDetails}
          />
        ) : routeId === "details" && selectedService && hasSelectedBooking ? (
          <DetailsPage
            selectedService={selectedService}
            selectedDate={appState.selectedDate}
            selectedSlotTime={appState.selectedSlotTime}
            onStatus={(statusMessage) =>
              setAppState((currentState) => ({
                ...currentState,
                statusMessage,
              }))
            }
            onValidDetails={handleValidDetails}
          />
        ) : routeId === "schedule" && selectedService ? (
          <SchedulePage
            selectedService={selectedService}
            selectedDate={appState.selectedDate}
            selectedSlotTime={appState.selectedSlotTime}
            slots={slots}
            onDateChange={handleDateChange}
            onSelectSlot={handleSelectSlot}
            onContinueToDetails={handleContinueToDetails}
          />
        ) : (
          <ServiceSelectionPage
            services={SERVICES}
            selectedService={selectedService}
            selectedServiceId={appState.selectedServiceId}
            onSelectService={handleSelectService}
            onContinue={handleContinueToSchedule}
          />
        )}
      </main>

      <StatusRegion message={appState.statusMessage} />
    </div>
  );
}

function getPageTitle(routeId) {
  if (routeId === "review") {
    return "Review appointment";
  }

  if (routeId === "details") {
    return "Booking details";
  }

  if (routeId === "schedule") {
    return "Schedule appointment";
  }

  return "Select service";
}

function getRouteSummary(routeId) {
  if (routeId === "review") {
    return "Review the selected appointment and submitted customer details.";
  }

  if (routeId === "details") {
    return "Enter required customer details for the selected appointment.";
  }

  if (routeId === "schedule") {
    return "Choose a supported fixture date and one available appointment time.";
  }

  return "Choose one deterministic service fixture before scheduling.";
}

function hasCompleteBookingSelection(state) {
  return Boolean(
    state.selectedServiceId &&
      isSupportedFixtureDate(state.selectedDate) &&
      isAvailableSlot(state.selectedDate, state.selectedSlotTime),
  );
}

function getDateChangeStatus(date, { clearedSelectedSlot }) {
  if (clearedSelectedSlot) {
    return SLOT_CLEARED_STATUS;
  }

  if (date === FIXTURE_DATE) {
    return "Availability loaded for June 16, 2026.";
  }

  if (date === ALTERNATE_FIXTURE_DATE) {
    return "Availability loaded for June 18, 2026.";
  }

  return "Choose a supported fixture date to show appointment times.";
}

function getRouteGuard(path, state) {
  if (path === BOOKING_ROUTES.schedule && !state.selectedServiceId) {
    return {
      path: BOOKING_ROUTES.services,
      message: SCHEDULE_GUARD_MESSAGE,
    };
  }

  if (path === BOOKING_ROUTES.details) {
    if (!state.selectedServiceId) {
      return {
        path: BOOKING_ROUTES.services,
        message: DETAILS_SERVICE_GUARD_MESSAGE,
      };
    }

    if (!hasCompleteBookingSelection(state)) {
      return {
        path: BOOKING_ROUTES.schedule,
        message: DETAILS_SCHEDULE_GUARD_MESSAGE,
      };
    }
  }

  if (path === BOOKING_ROUTES.review) {
    if (!state.selectedServiceId) {
      return {
        path: BOOKING_ROUTES.services,
        message: REVIEW_SERVICE_GUARD_MESSAGE,
      };
    }

    if (!hasCompleteBookingSelection(state)) {
      return {
        path: BOOKING_ROUTES.schedule,
        message: REVIEW_SCHEDULE_GUARD_MESSAGE,
      };
    }

    if (!state.submittedCustomerDetails) {
      return {
        path: BOOKING_ROUTES.details,
        message: REVIEW_DETAILS_GUARD_MESSAGE,
      };
    }
  }

  return null;
}
