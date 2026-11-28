'use client'

import Link from 'next/link'
import { useState } from 'react'
import { ChevronRight, MessageSquareReply } from 'lucide-react'
import { useOperator } from './store'
import { AppHeader } from './app-header'
import { Evidence } from './home-view'
import { EvidenceTrail } from './evidence-trail'
import { goalClock, goalHeadline, goalText, goalTone, goalWord } from './goal-status'
import { caseActivity, featuredRecord, openQuestion, type Goal, type GoalQuestion } from '@/lib/operator/project'
import type { FeaturedCase, GoalTerm } from '@/lib/operator/types'
import { clock, dayClock, utcClock, utcDay } from '@/lib/operator/format'
import { cn } from '@/lib/utils'

export function GoalView({ id }: { id: string }) {
  const { state, loaded } = useOperator()
  const goal = state.goals[id]
  const record = featuredRecord(state, id)

  return (
    <div className="flex flex-1 flex-col">
      <AppHeader back={{ href: '/goals', label: 'All goals' }} />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-7 px-4 pb-10 pt-5">
        {!loaded ? (
          <div className="h-60 animate-pulse rounded-xl bg-card" aria-busy="true" />
        ) : record?.kind === 'subgoal' ? (
          <SubgoalDetail c={record.c} />
        ) : goal ? (
          <GoalDetail goal={goal} taskTitle={goal.task ? state.tasks[goal.task]?.title : undefined} featured={goal.featured ? state.featured : undefined} />
        ) : (
          <p className="text-sm text-muted-foreground">
            This goal is not in the harness log.{' '}
            <Link href="/goals" className="text-foreground underline underline-offset-4">
              See all goals
            </Link>
          </p>
        )}
      </main>
    </div>
  )
}

function GoalHeader({ goal }: { goal: Goal }) {
  const at = goal.checkedAt ? goalClock(goal, goal.checkedAt) : undefined
  const reading = goal.featured && goal.observed ? goal.observed.replace(/^Mode /, '') : goalWord[goal.status]
  return (
    <header className="flex flex-col gap-3">
      <p className="font-mono text-xs text-muted-foreground">
        Standing goal · since {goal.featured ? utcDay(goal.createdAt) : dayClock(goal.createdAt)}
      </p>
      <h1 className="text-pretty text-2xl font-semibold leading-tight tracking-tight">{goal.text}</h1>
      <p className="text-sm font-medium">{goalHeadline(goal)}</p>
      <p className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
        {goal.dropped ? (
          <span>Dropped {dayClock(goal.dropped.at)}. No more checks run.</span>
        ) : at ? (
          <>
            <span className={cn('size-2.5 rounded-full', goalTone[goal.status])} aria-hidden="true" />
            <span>
              Last observed at {at} · {reading}
            </span>
            <span className={cn('rounded-full bg-secondary px-2 py-0.5 text-[11px] font-medium', goalText[goal.status])}>
              {goalWord[goal.status]}
            </span>
          </>
        ) : (
          <span>Not observed yet.</span>
        )}
      </p>
      <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
        The first line is the saved goal. The second is only what the last observation saw.
      </p>
    </header>
  )
}

function GoalDetail({ goal, taskTitle, featured }: { goal: Goal; taskTitle?: string; featured?: FeaturedCase }) {
  const q = openQuestion(goal)
  const agreed = goal.terms.filter((t) => t.status === 'agreed')
  const proposed = goal.terms.filter((t) => t.status === 'proposed')
  const declined = goal.terms.filter((t) => t.status === 'declined')
  const answered = goal.questions.filter((x) => x.answer)
  const checks = [...goal.checks].reverse()

  return (
    <>
      <GoalHeader goal={goal} />

      {q ? <AnswerQuestion question={q} terms={goal.terms} /> : null}

      <Section title="What you asked">
        {goal.asked ? (
          <figure className="flex flex-col gap-2 rounded-xl border border-border bg-card p-4">
            <blockquote className="text-pretty text-base leading-relaxed">{`\u201C${goal.asked}\u201D`}</blockquote>
            <figcaption className="font-mono text-xs text-muted-foreground">
              You · {goal.featured ? utcDay(goal.createdAt) : dayClock(goal.createdAt)}
            </figcaption>
          </figure>
        ) : (
          <p className="text-sm text-muted-foreground">The operator set this goal up. You have not asked for it in your own words.</p>
        )}
      </Section>

      <Section title={`Saved definition · revision ${goal.revision}`} note="Only agreed terms are saved. The next check runs against these.">
        {agreed.length ? (
          <TermList terms={agreed} />
        ) : (
          <p className="text-sm text-muted-foreground">Nothing is agreed yet.</p>
        )}
      </Section>

      {proposed.length ? (
        <Section title="Proposed by the operator" note="Its reading of your request. Not part of the saved goal until you agree.">
          <TermList terms={proposed} />
        </Section>
      ) : null}

      {declined.length ? (
        <Section title="Not part of this goal">
          <TermList terms={declined} />
        </Section>
      ) : null}

      {answered.length ? (
        <Section title="Your answers">
          <ul className="flex flex-col gap-2">
            {answered.map((a) => (
              <li key={a.requestId} className="flex flex-col gap-1 rounded-xl border border-border bg-card p-4">
                <p className="text-pretty text-sm text-muted-foreground">{a.question}</p>
                <p className="text-pretty text-sm font-medium">{a.answer?.label ?? a.answer?.text}</p>
                <p className="font-mono text-xs text-muted-foreground">
                  You · {a.answer ? clock(a.answer.at) : ''} · event #{a.answer?.seq}
                </p>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {featured ? (
        <FeaturedSections c={featured} />
      ) : (
        <>
          <Section title="Latest check" note="Each check runs in a fresh worker. The harness keeps the result after the worker exits.">
            {goal.command ? (
              <div className="flex flex-col gap-3">
                <p className="text-pretty text-sm">
                  <span className={cn('font-medium', goalText[goal.status])}>{goalWord[goal.status]}</span>
                  {goal.observed ? ` · ${goal.observed}` : ''}
                </p>
                <Evidence command={goal.command} output={goal.output} seq={goal.checkedSeq} />
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No check has run yet.</p>
            )}
          </Section>

          {checks.length > 1 ? (
            <Section title="Check history">
              <ol className="flex flex-col divide-y divide-border overflow-hidden rounded-xl border border-border bg-card">
                {checks.map((c) => (
                  <li key={c.seq}>
                    <details>
                      <summary className="flex min-h-12 cursor-pointer items-center gap-3 px-4 py-2.5">
                        <span className="w-11 shrink-0 font-mono text-xs text-muted-foreground">{clock(c.at)}</span>
                        <span className={cn('size-2 shrink-0 rounded-full', goalTone[c.status])} aria-hidden="true" />
                        <span className="min-w-0 flex-1 text-pretty text-sm">{c.observed}</span>
                      </summary>
                      <div className="px-4 pb-4">
                        <Evidence command={c.command} output={c.output} seq={c.seq} />
                      </div>
                    </details>
                  </li>
                ))}
              </ol>
            </Section>
          ) : null}
        </>
      )}

      {goal.task ? (
        <Section title="Set up by">
          <Link
            href={`/work/${goal.task}`}
            className="flex min-h-14 items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 hover:bg-secondary/60"
          >
            <span className="min-w-0 flex-1 text-pretty text-sm">{taskTitle ?? 'The task that set up this goal'}</span>
            <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          </Link>
        </Section>
      ) : null}
    </>
  )
}

function Facts({ rows }: { rows: { k: string; v: React.ReactNode; mono?: boolean }[] }) {
  return (
    <dl className="flex flex-col divide-y divide-border">
      {rows.map((r) => (
        <div key={r.k} className="flex items-baseline justify-between gap-4 py-2 text-sm">
          <dt className="shrink-0 text-muted-foreground">{r.k}</dt>
          <dd className={cn('min-w-0 break-all text-right', r.mono && 'font-mono text-xs')}>{r.v}</dd>
        </div>
      ))}
    </dl>
  )
}

function IdLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="font-mono text-xs underline underline-offset-4 hover:text-foreground">
      {children}
    </Link>
  )
}

function FeaturedSections({ c }: { c: FeaturedCase }) {
  const { subgoal: sg, work, attempt, artifact, service, observation: o, review: r } = c
  const activity = caseActivity(c, 'goal')
  const decisive = activity.find((i) => i.ref === o.id && i.kind === 'verification')?.seq ?? 0
  const artifactHref = `/work/${work.id}#${artifact.id}`

  return (
    <>
      <Section title="Delivery" note="The operator split delivery into a subgoal and delegated it to a worker.">
        <Link
          href={`/goals/${sg.id}`}
          className="flex min-h-14 items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 hover:bg-secondary/60"
        >
          <span className="flex min-w-0 flex-1 flex-col gap-1">
            <span className="text-pretty text-sm font-medium">{sg.text}</span>
            <span className="font-mono text-xs text-muted-foreground">
              {sg.id} · Delivered · revision {sg.revision} · attempt {attempt.id} exited {attempt.exitCode}
            </span>
          </span>
          <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
        </Link>
      </Section>

      <section id={o.id} aria-labelledby={`${o.id}-h`} className="flex scroll-mt-24 flex-col gap-3">
        <div className="flex flex-col gap-1">
          <h2 id={`${o.id}-h`} className="text-sm font-semibold">
            Who checked it, and when
          </h2>
          <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
            An observation from outside the worker. It decides the Holding label above.
          </p>
        </div>
        <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4">
          <ol className="flex flex-col gap-2 text-sm">
            <li className="flex gap-3">
              <span className="w-16 shrink-0 font-mono text-xs leading-5 text-muted-foreground">{utcClock(o.changedAt, true)}</span>
              <span className="text-pretty">
                Changed the mode to <span className="font-mono">{o.changedTo}</span>
              </span>
            </li>
            <li className="flex gap-3">
              <span className="w-16 shrink-0 font-mono text-xs leading-5 text-muted-foreground">{utcClock(o.at, true)}</span>
              <span className="text-pretty">
                Measured <span className="font-mono">{o.measured}</span> on the target and{' '}
                <span className="font-mono">{o.sibling.mode}</span> on the sibling, which was left alone
              </span>
            </li>
          </ol>
          <Evidence command={o.command} output={o.output} />
          <Facts
            rows={[
              { k: 'Observation', v: o.id, mono: true },
              { k: 'Checked by', v: o.source.label },
              { k: 'Against', v: `Goal revision ${o.goalRevision}` },
              { k: 'Service under test', v: <a href={`#${service.id}`} className="underline underline-offset-4">{service.id}</a>, mono: true },
              { k: 'File it runs', v: <IdLink href={artifactHref}>{artifact.id}</IdLink>, mono: true },
            ]}
          />
          <p className="text-xs text-muted-foreground">Times are fixed fixture times in UTC.</p>
        </div>
      </section>

      <section id={service.id} aria-labelledby={`${service.id}-h`} className="flex scroll-mt-24 flex-col gap-3">
        <div className="flex flex-col gap-1">
          <h2 id={`${service.id}-h`} className="text-sm font-semibold">
            What kept running after the worker exited
          </h2>
          <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
            The worker exited at {utcClock(attempt.endedAt, true)}. The harness then started this service from its file.
          </p>
        </div>
        <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4">
          <p className="flex items-center gap-2 text-sm font-medium">
            <span className="size-2 rounded-full bg-verified" aria-hidden="true" />
            {service.name} · running
          </p>
          <Evidence command={service.command} />
          <Facts
            rows={[
              { k: 'Service', v: service.id, mono: true },
              { k: 'Runs', v: <IdLink href={artifactHref}>{`${artifact.filename} (${artifact.id})`}</IdLink> },
              { k: 'Scheduler', v: `${service.scheduler} job ${service.job}` },
              { k: 'Started by', v: service.startedBy },
              { k: 'Started', v: `${utcClock(service.startedAt, true)} UTC`, mono: true },
            ]}
          />
        </div>
      </section>

      <section id={r.id} aria-labelledby={`${r.id}-h`} className="flex scroll-mt-24 flex-col gap-3">
        <div className="flex flex-col gap-1">
          <h2 id={`${r.id}-h`} className="text-sm font-semibold">
            Operator review
          </h2>
          <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
            A goal review reads evidence. It does not need a worker, so no container was launched.
          </p>
        </div>
        <figure className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4">
          <blockquote className="text-pretty text-base leading-relaxed">{`\u201C${r.report}\u201D`}</blockquote>
          <figcaption className="text-xs text-muted-foreground">
            Cites{' '}
            {r.cites.map((id) => (
              <a key={id} href={`#${id}`} className="font-mono underline underline-offset-4">
                {id}
              </a>
            ))}
          </figcaption>
          <Facts
            rows={[
              { k: 'Review', v: r.id, mono: true },
              { k: 'Operator run', v: r.run, mono: true },
              { k: 'Operator', v: r.operator, mono: true },
              { k: 'Assessed', v: `Goal revision ${r.goalRevision}` },
              { k: 'Workers started', v: String(r.workersStarted) },
              { k: 'At', v: `${utcClock(r.at, true)} UTC`, mono: true },
            ]}
          />
        </figure>
      </section>

      <Section title="Why the goal is still active">
        <p className="text-pretty rounded-xl border border-border bg-card p-4 text-sm leading-relaxed">{r.decision.rationale}</p>
      </Section>

      <Section title="Activity" note="Each step names who acted. Harness tool calls expand in place.">
        <EvidenceTrail items={activity} outcomeSeq={decisive} />
      </Section>
    </>
  )
}

function SubgoalDetail({ c }: { c: FeaturedCase }) {
  const { goal, subgoal: sg, work, attempt, artifact } = c
  return (
    <>
      <header className="flex flex-col gap-3">
        <p className="font-mono text-xs text-muted-foreground">
          Subgoal of{' '}
          <Link href={`/goals/${goal.id}`} className="underline underline-offset-4">
            {goal.text}
          </Link>{' '}
          · revision {sg.parentRevision}
        </p>
        <h1 className="text-pretty text-2xl font-semibold leading-tight tracking-tight">{sg.text}</h1>
        <p className="text-sm font-medium">Delivered · Revision {sg.revision}</p>
      </header>

      <Section title="Delegated work">
        <Link
          href={`/work/${work.id}`}
          className="flex min-h-14 items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 hover:bg-secondary/60"
        >
          <span className="flex min-w-0 flex-1 flex-col gap-1">
            <span className="text-pretty text-sm font-medium">{work.title}</span>
            <span className="font-mono text-xs text-muted-foreground">
              {work.id} · attempt {attempt.id} · exit {attempt.exitCode}
            </span>
          </span>
          <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
        </Link>
      </Section>

      <Section title="What delivered it">
        <Link
          href={`/work/${work.id}#${artifact.id}`}
          className="flex min-h-14 items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 hover:bg-secondary/60"
        >
          <span className="flex min-w-0 flex-1 flex-col gap-1">
            <span className="font-mono text-sm">{artifact.filename}</span>
            <span className="break-all font-mono text-xs text-muted-foreground">
              {artifact.id} · sha256 {artifact.sha256.slice(0, 12)}
            </span>
          </span>
          <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
        </Link>
      </Section>
    </>
  )
}

function Section({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <h2 className="text-sm font-semibold">{title}</h2>
        {note ? <p className="text-pretty text-xs leading-relaxed text-muted-foreground">{note}</p> : null}
      </div>
      {children}
    </section>
  )
}

const originLabel: Record<GoalTerm['origin'], string> = { owner: 'You asked', operator: 'Operator' }

function TermList({ terms }: { terms: GoalTerm[] }) {
  return (
    <dl className="flex flex-col divide-y divide-border overflow-hidden rounded-xl border border-border bg-card">
      {terms.map((t) => (
        <div
          key={t.id}
          className={cn('flex flex-col gap-1 px-4 py-3', t.status === 'proposed' && 'border-l-0 bg-well', t.status === 'declined' && 'opacity-70')}
        >
          <div className="flex items-center justify-between gap-3">
            <dt className="text-xs text-muted-foreground">{t.label}</dt>
            <TermBadge term={t} />
          </div>
          <dd className={cn('text-pretty text-sm', t.status === 'declined' && 'line-through')}>{t.value}</dd>
        </div>
      ))}
    </dl>
  )
}

function TermBadge({ term }: { term: GoalTerm }) {
  if (term.status === 'proposed')
    return (
      <span className="shrink-0 rounded-full border border-dashed border-attention/70 px-2 py-0.5 text-[11px] text-attention">
        Proposed
      </span>
    )
  if (term.status === 'declined')
    return <span className="shrink-0 rounded-full bg-secondary px-2 py-0.5 text-[11px] text-muted-foreground">Declined</span>
  return (
    <span className="shrink-0 rounded-full bg-verified/15 px-2 py-0.5 text-[11px] text-verified">
      {term.origin === 'owner' ? originLabel.owner : 'Agreed'}
    </span>
  )
}

function AnswerQuestion({ question, terms }: { question: GoalQuestion; terms: GoalTerm[] }) {
  const { send } = useOperator()
  const recommended = question.options.find((o) => o.recommended)?.id
  const [choice, setChoice] = useState<string | undefined>(recommended)
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string>()
  const about = terms.filter((t) => question.about.includes(t.id))

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    const words = text.trim()
    if (!words && !choice) return setError('Pick an option or write an answer.')
    setBusy(true)
    setError(undefined)
    const r = await send({ kind: 'goal-answer', requestId: question.requestId, ...(words ? { text: words } : { optionId: choice }) })
    setBusy(false)
    if (!r.ok) setError(r.error ?? 'The harness did not accept the answer.')
    else setText('')
  }

  return (
    <section aria-labelledby="question-h" className="rise flex flex-col gap-4 rounded-2xl border border-attention/40 bg-card p-4">
      <p className="flex items-center gap-1.5 text-xs font-medium text-attention">
        <MessageSquareReply className="size-3.5" aria-hidden="true" />
        Question for you · asked {clock(question.at)}
      </p>
      <h2 id="question-h" className="text-pretty text-base font-medium leading-snug">
        {question.question}
      </h2>
      {about.length ? (
        <p className="text-xs text-muted-foreground">About: {about.map((t) => t.label.toLowerCase()).join(', ')}</p>
      ) : null}

      <form onSubmit={submit} className="flex flex-col gap-3">
        <fieldset className="flex flex-col gap-2" disabled={busy}>
          <legend className="sr-only">Your answer</legend>
          {question.options.map((o) => (
            <label
              key={o.id}
              className={cn(
                'flex min-h-11 cursor-pointer gap-3 rounded-xl border p-3 transition-colors',
                choice === o.id && !text.trim() ? 'border-foreground/60 bg-secondary' : 'border-border hover:bg-secondary/60',
              )}
            >
              <input
                type="radio"
                name={`answer-${question.requestId}`}
                value={o.id}
                checked={choice === o.id}
                onChange={() => {
                  setChoice(o.id)
                  setText('')
                }}
                className="mt-1 size-4 shrink-0 accent-[var(--color-foreground)]"
              />
              <span className="flex min-w-0 flex-col gap-1">
                <span className="flex flex-wrap items-center gap-2 text-sm font-medium">
                  {o.label}
                  {o.recommended ? (
                    <span className="rounded-full bg-secondary px-2 py-0.5 text-[11px] font-normal text-muted-foreground">Suggested</span>
                  ) : null}
                </span>
                <span className="text-pretty text-sm leading-relaxed text-muted-foreground">{o.consequence}</span>
              </span>
            </label>
          ))}
          <label className="flex flex-col gap-1.5 pt-1">
            <span className="text-xs text-muted-foreground">Or answer in your own words</span>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={2}
              maxLength={2000}
              placeholder="For example: keep root ownership, but ask before fixing"
              className="w-full resize-none rounded-xl border border-border bg-well px-3 py-2.5 text-base leading-relaxed placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            />
          </label>
        </fieldset>
        {error ? (
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>
        ) : null}
        <button
          type="submit"
          disabled={busy}
          className="flex min-h-11 items-center justify-center rounded-lg bg-attention px-4 text-sm font-medium text-attention-foreground hover:opacity-90 disabled:opacity-60"
        >
          {busy ? 'Sending' : text.trim() ? 'Send answer' : 'Answer'}
        </button>
        <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
          Checks keep running while this is open. Your answer changes the definition the next check uses.
        </p>
      </form>
    </section>
  )
}
