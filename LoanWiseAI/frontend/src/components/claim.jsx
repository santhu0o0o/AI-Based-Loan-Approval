import { CalendarClock, CheckSquare, FileText, ShieldAlert, Square } from 'lucide-react';
import { useMemo, useState } from 'react';
import { CLAIM_WARNINGS, claimDocuments, claimSteps } from '../lib/claimSteps.js';
import { rupees, yearsLabel } from '../lib/format.js';

/** Detailed "how to actually get this loan" guide, shown after a likely-approved result. */
export default function ClaimSteps({ answers = {}, emi }) {
  const steps = useMemo(() => claimSteps(answers), [answers]);
  const docs = useMemo(() => claimDocuments(answers), [answers]);
  const [ticked, setTicked] = useState(() => new Set());

  const total = docs.reduce((n, g) => n + g.items.length, 0);
  const toggle = (key) =>
    setTicked((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });

  return (
    <section className="claim" aria-labelledby="claim-title">
      <header className="claim-head">
        <p className="claim-kicker">Your plan looks good. Here is what happens next.</p>
        <h2 id="claim-title">How to claim your loan, step by step</h2>
        <p className="claim-lead">
          {answers?.loan_amount ? (
            <>
              You asked for <strong>{rupees(answers.loan_amount)}</strong>
              {answers?.loan_term ? <> over <strong>{yearsLabel(answers.loan_term)}</strong></> : null}
              {emi ? <> at roughly <strong>{rupees(Math.round(emi))}</strong> a month</> : null}.{' '}
            </>
          ) : null}
          From formal application to money in hand usually takes <strong>about 1 to 3 weeks</strong>. Personal
          loans can be faster, and property loans can take longer because of the legal and valuation checks.
        </p>
      </header>

      <ol className="claim-steps">
        {steps.map((s, i) => (
          <li key={s.id} className="claim-step">
            <span className="claim-num" aria-hidden="true">
              {i + 1}
            </span>
            <div className="claim-body">
              <div className="claim-step-head">
                <h3>{s.title}</h3>
                <span className="claim-when">
                  <CalendarClock size={16} aria-hidden="true" />
                  {s.when}
                </span>
              </div>
              <p className="claim-summary">{s.summary}</p>
              <ul className="claim-points">
                {s.points.map((p, j) => (
                  <li key={j}>{p}</li>
                ))}
              </ul>
            </div>
          </li>
        ))}
      </ol>

      <div className="claim-docs" aria-labelledby="claim-docs-title">
        <div className="claim-docs-head">
          <h3 id="claim-docs-title">
            <FileText size={22} aria-hidden="true" />
            Document checklist
          </h3>
          <span className="claim-docs-count" aria-live="polite">
            {ticked.size} of {total} ready
          </span>
        </div>
        <p className="claim-docs-note">
          Tick items off as you gather them. This list is based on your answers. Your lender may ask for more.
        </p>
        <div className="claim-docs-grid">
          {docs.map((g) => (
            <fieldset key={g.id} className="claim-doc-group">
              <legend>{g.title}</legend>
              {g.items.map((item, j) => {
                const key = `${g.id}:${j}`;
                const on = ticked.has(key);
                const Icon = on ? CheckSquare : Square;
                return (
                  <label key={key} className={`claim-doc${on ? ' is-on' : ''}`}>
                    <input type="checkbox" checked={on} onChange={() => toggle(key)} className="sr-only" />
                    <Icon size={20} aria-hidden="true" />
                    <span>{item}</span>
                  </label>
                );
              })}
            </fieldset>
          ))}
        </div>
      </div>

      <aside className="claim-warn" aria-labelledby="claim-warn-title">
        <h3 id="claim-warn-title">
          <ShieldAlert size={22} aria-hidden="true" />
          Stay safe from loan fraud
        </h3>
        <ul>
          {CLAIM_WARNINGS.map((w, i) => (
            <li key={i}>{w}</li>
          ))}
        </ul>
      </aside>
    </section>
  );
}
