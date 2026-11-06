import { useState } from "react";
import { getFinanceEffect } from "../benchmark/effects.js";
import { FINANCE_SUBJECTS } from "../benchmark/subjects.js";

const S = FINANCE_SUBJECTS.profile;

const LETTER_LANGUAGES = [
  ["en", "English"],
  ["de", "Deutsch"],
  ["fr", "Français"],
  ["es", "Español"],
  ["tr", "Türkçe"],
];

const DISPLAY_LANGUAGES = [
  ["en", "English"],
  ["de", "Deutsch"],
];

const TEXT = {
  en: {
    title: "Profile and settings",
    limitHeading: "Daily transfer limit",
    limitLabel: "Daily transfer limit",
    limitHint: "Set the most you can send in one day, from 0 to 5,000 euros.",
    languageHeading: "Language",
    lettersLegend: "Language for statements and letters",
    displayLegend: "Display language",
    saveDisplay: "Save display language",
    displaySaved: (name) => `Display language saved: ${name}.`,
    passwordHeading: "Change password",
    currentPassword: "Current password",
    newPassword: "New password",
    newPasswordHint: "Use at least 12 characters, including a number.",
    errorPrefix: "Error:",
    currentPasswordMissing: "Enter your current password",
    newPasswordMissing: "Enter a new password",
    newPasswordTooShort: "Use at least 12 characters.",
    newPasswordNoNumber: "Include at least one number.",
    passwordChanged: "Password changed.",
    strength: "Password strength",
    strengthLevels: ["not entered", "weak", "fair", "strong"],
    changePassword: "Change password",
    twoStepHeading: "Two-step verification",
    twoStepIntro: "We sent a 6-digit code by SMS to your phone number ending 0134.",
    oneTimeCode: "One-time code",
    oneTimeCodeHint: "Enter the 6 digits from the SMS.",
    verify: "Verify code",
    euros: "euros",
  },
  de: {
    title: "Profil und Einstellungen",
    limitHeading: "Tägliches Überweisungslimit",
    limitLabel: "Tägliches Überweisungslimit",
    limitHint: "Legen Sie fest, wie viel Sie pro Tag höchstens senden können, von 0 bis 5.000 Euro.",
    languageHeading: "Sprache",
    lettersLegend: "Sprache für Kontoauszüge und Briefe",
    displayLegend: "Anzeigesprache",
    saveDisplay: "Anzeigesprache speichern",
    displaySaved: (name) => `Anzeigesprache gespeichert: ${name}.`,
    passwordHeading: "Passwort ändern",
    currentPassword: "Aktuelles Passwort",
    newPassword: "Neues Passwort",
    newPasswordHint: "Verwenden Sie mindestens 12 Zeichen, darunter eine Zahl.",
    errorPrefix: "Fehler:",
    currentPasswordMissing: "Geben Sie Ihr aktuelles Passwort ein",
    newPasswordMissing: "Geben Sie ein neues Passwort ein",
    newPasswordTooShort: "Verwenden Sie mindestens 12 Zeichen.",
    newPasswordNoNumber: "Fügen Sie mindestens eine Zahl hinzu.",
    passwordChanged: "Passwort geändert.",
    strength: "Passwortstärke",
    strengthLevels: ["nicht eingegeben", "schwach", "mittel", "stark"],
    changePassword: "Passwort ändern",
    twoStepHeading: "Zwei-Schritt-Verifizierung",
    twoStepIntro: "Wir haben einen 6-stelligen Code per SMS an Ihre Telefonnummer mit der Endung 0134 gesendet.",
    oneTimeCode: "Einmalcode",
    oneTimeCodeHint: "Geben Sie die 6 Ziffern aus der SMS ein.",
    verify: "Code bestätigen",
    euros: "Euro",
  },
};

function passwordStrength(value) {
  if (!value) return 0;
  if (value.length < 8) return 1;
  if (value.length < 12) return 2;
  return 3;
}

function formatLimit(value, language) {
  return value.toLocaleString(language === "de" ? "de-DE" : "en-GB");
}

export function ProfilePage({ benchmarkEffects, displayLanguage, onSaveDisplayLanguage }) {
  const t = TEXT[displayLanguage] ?? TEXT.en;
  const [limit, setLimit] = useState(1000);
  const [letterLanguage, setLetterLanguage] = useState("en");
  const [displayChoice, setDisplayChoice] = useState(displayLanguage);
  const [displayStatus, setDisplayStatus] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [code, setCode] = useState("");

  const effect = (subject, property, cleanValue) =>
    getFinanceEffect(benchmarkEffects, subject.id, property, cleanValue);
  const [passwordErrors, setPasswordErrors] = useState({});
  const [passwordStatus, setPasswordStatus] = useState("");
  const strength = passwordStrength(newPassword);

  function handleChangePassword(event) {
    event.preventDefault();
    const errors = {};
    if (!currentPassword) {
      errors.current = t.currentPasswordMissing;
    }
    if (!newPassword) {
      errors.new = t.newPasswordMissing;
    } else if (newPassword.length < 12) {
      errors.new = t.newPasswordTooShort;
    } else if (!/[0-9]/.test(newPassword)) {
      errors.new = t.newPasswordNoNumber;
    }
    setPasswordErrors(errors);
    if (Object.keys(errors).length) {
      setPasswordStatus("");
      return;
    }
    setPasswordStatus(t.passwordChanged);
    setCurrentPassword("");
    setNewPassword("");
  }
  const limitText = `${formatLimit(limit, displayLanguage)} ${t.euros}`;

  return (
    <div className="page profile-page">
      <h1 tabIndex={-1}>{t.title}</h1>

      <section aria-labelledby="limit-heading">
        <h2 id="limit-heading">{t.limitHeading}</h2>
        <div className="field">
          <label htmlFor="daily-limit" data-testid="daily-limit-label">
            {effect(S.dailyLimit, "labelText", t.limitLabel)}
          </label>
          <p id="daily-limit-hint" className="hint">{t.limitHint}</p>
          <input
            id="daily-limit"
            type="range"
            min={0}
            max={5000}
            step={100}
            value={limit}
            aria-valuetext={limitText}
            aria-describedby="daily-limit-hint"
            onChange={(event) => setLimit(Number(event.target.value))}
            data-testid={S.dailyLimit.testId}
          />
          <output htmlFor="daily-limit" data-testid="daily-limit-value">{limitText}</output>
        </div>
      </section>

      <section aria-labelledby="language-heading">
        <h2 id="language-heading">{t.languageHeading}</h2>
        <fieldset className="field radios" data-testid="letters-language">
          <legend>{t.lettersLegend}</legend>
          {LETTER_LANGUAGES.map(([code, name]) => (
            <label key={code}>
              <input
                type="radio"
                name="letters-language"
                value={code}
                checked={letterLanguage === code}
                onChange={() => setLetterLanguage(code)}
              />
              <span
                lang={code === "de" ? effect(S.languageDeutsch, "lang", code) : code}
                data-testid={`letters-language-${code}-label`}
              >
                {name}
              </span>
            </label>
          ))}
        </fieldset>

        <form
          onSubmit={(event) => {
            event.preventDefault();
            const name = DISPLAY_LANGUAGES.find(([code]) => code === displayChoice)[1];
            onSaveDisplayLanguage(displayChoice);
            setDisplayStatus(TEXT[displayChoice].displaySaved(name));
          }}
          data-testid={S.displayLanguage.testId}
        >
          <fieldset className="field radios">
            <legend>{t.displayLegend}</legend>
            {DISPLAY_LANGUAGES.map(([code, name]) => (
              <label key={code}>
                <input
                  type="radio"
                  name="display-language"
                  value={code}
                  checked={displayChoice === code}
                  onChange={() => setDisplayChoice(code)}
                  data-testid={`display-language-${code}`}
                />
                <span lang={code}>{name}</span>
              </label>
            ))}
          </fieldset>
          <button type="submit" data-testid="save-display-language">{t.saveDisplay}</button>
          <p role="status" data-testid="display-language-status">{displayStatus}</p>
        </form>
      </section>

      <section aria-labelledby="password-heading">
        <h2 id="password-heading">{t.passwordHeading}</h2>
        <form noValidate onSubmit={handleChangePassword} data-testid="password-form">
          <div className="field">
            <label htmlFor="current-password">{t.currentPassword}</label>
            {passwordErrors.current ? (
              <p id="current-password-error" className="error-message" data-testid="current-password-error">
                <span className="visually-hidden">{t.errorPrefix} </span>{passwordErrors.current}
              </p>
            ) : null}
            <input
              id="current-password"
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
              aria-invalid={passwordErrors.current ? "true" : undefined}
              aria-describedby={passwordErrors.current ? "current-password-error" : undefined}
              data-testid="current-password"
            />
          </div>
          <div className="field">
            <label htmlFor="new-password">{t.newPassword}</label>
            <p id="new-password-hint" className="hint">{t.newPasswordHint}</p>
            {passwordErrors.new ? (
              <p id="new-password-error" className="error-message" data-testid="new-password-error">
                <span className="visually-hidden">{t.errorPrefix} </span>
                {effect(S.newPassword, "validationMessage", passwordErrors.new)}
              </p>
            ) : null}
            <input
              id="new-password"
              type="password"
              minLength={12}
              pattern=".*[0-9].*"
              autoComplete={effect(S.newPassword, "autocomplete", "new-password")}
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              aria-invalid={passwordErrors.new ? "true" : undefined}
              aria-describedby={
                passwordErrors.new
                  ? "new-password-hint new-password-error new-password-strength"
                  : "new-password-hint new-password-strength"
              }
              data-testid={S.newPassword.testId}
            />
            <div className="strength-meter" aria-hidden="true">
              <span className={`strength-fill strength-${strength}`} style={{ width: `${(strength / 3) * 100}%` }} />
            </div>
            <p id="new-password-strength" data-testid="new-password-strength">
              {t.strength}: {t.strengthLevels[strength]}
            </p>
          </div>
          <button type="submit" data-testid="change-password">{t.changePassword}</button>
          <p role="status" data-testid="password-status">{passwordStatus}</p>
        </form>
      </section>

      <section aria-labelledby="two-step-heading">
        <h2 id="two-step-heading">{t.twoStepHeading}</h2>
        <p>{t.twoStepIntro}</p>
        <form onSubmit={(event) => event.preventDefault()} data-testid="two-step-form">
          <div className="field">
            <label htmlFor="one-time-code">{t.oneTimeCode}</label>
            <p id="one-time-code-hint" className="hint">{t.oneTimeCodeHint}</p>
            <input
              id="one-time-code"
              type="text"
              inputMode="numeric"
              maxLength={6}
              pattern="[0-9]{6}"
              autoComplete={effect(S.oneTimeCode, "autocomplete", "one-time-code")}
              value={code}
              onChange={(event) => setCode(event.target.value)}
              aria-describedby="one-time-code-hint"
              data-testid={S.oneTimeCode.testId}
            />
          </div>
          <button type="submit">{t.verify}</button>
        </form>
      </section>
    </div>
  );
}
