# Booking Scheduler Local SPA

Booking Scheduler is a deterministic React application used as the normal
product baseline for future AccessGraph benchmark work. This phase contains
only the functional booking flow; controlled case wiring is intentionally
outside its scope.

## Routes

- `/services`
- `/schedule`
- `/details`
- `/review`

The app preserves route guards and carries the selected service, date, time,
and customer details through the four-step flow.

## Deterministic Fixtures

The supported appointment dates are June 16 and June 18, 2026. Each exposes a
fixed mix of available and unavailable times. Other dates show guidance to
choose a supported fixture date.

## Run Locally

```powershell
cd benchmarks/local-spas/booking-scheduler
npm.cmd ci
npm.cmd run dev
```

Build the standalone SPA with:

```powershell
npm.cmd run build
```

Build output and installed dependencies remain local and are ignored by Git.
