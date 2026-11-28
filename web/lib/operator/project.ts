import type {
  CatalogAccess,
  CatalogSource,
  ConnectorTool,
  SkillRef,
  VerificationClaim,
  CredentialField,
  DecisionOption,
  DnsRecordChange,
  FeaturedCase,
  GoalTerm,
  OperatorEvent,
  SelfTest,
  TaskHorizon,
  VerificationMethod,
} from './types'
import { FEATURED_CASE } from './scenario'

export type TrailKind =
  | 'received'
  | 'understood'
  | 'step'
  | 'change'
  | 'diagnose'
  | 'answer'
  | 'verification'
  | 'waiting'
  | 'resumed'
  | 'completed'
  | 'stopped'
  | 'credential'
  | 'decision'
  | 'message'
  | 'skill'
  | 'opened'
  | 'resolved'

export type TrailItem = {
  seq: number
  at: string
  kind: TrailKind
  title: string
  detail?: string
  command?: string
  output?: string
  routine?: boolean
  tone?: 'good' | 'bad' | 'attention'
  link?: { href: string; label: string }
  skill?: SkillRef
  /** Who acted, for fixture records that carry explicit attribution. */
  actor?: string
  /** Record ID shown in place of the event number for fixture records. */
  ref?: string
}

export type Verification = {
  seq: number
  at: string
  result: 'passed' | 'failed'
  method: VerificationMethod
  check: string
  command: string
  output: string
  claims?: VerificationClaim[]
}

export type Project = {
  id: string
  name: string
  description: string
  hostname: string
  repo: string
  upstream: string
  catalog: CatalogSource
  memory?: string
  registeredAt: string
  registeredSeq: number
  relatedTasks: string[]
}

export type Task = {
  id: string
  title: string
  source: 'owner' | 'schedule' | 'incident'
  horizon: TaskHorizon
  /** Standing tasks: the goal the operator keeps true, and its latest check. */
  goal?: string
  goalState?: { status: 'holding' | 'drift' | 'blocked'; observed: string; seq: number; at: string }
  /** Long-running tasks: latest checkpoint. */
  progress?: { done: number; total: number; note: string; seq: number; at: string }
  receivedAt: string
  incident?: string
  project?: string
  credentialRequest?: string
  interpretation?: string
  plan: string[]
  answer?: { text: string; seq: number; at: string }
  verification?: Verification
  waiting?: { on: 'credential' | 'decision' | 'reply'; seq: number }
  stopped?: { seq: number; at: string }
  completed?: { seq: number; at: string; summary: string }
  skillUsed?: string
  used: TaskUsage
  trail: TrailItem[]
  lastAt: string
}

export type TaskUsage = {
  memoriesRead: { memory: string; seq: number; why: string }[]
  memoriesWritten: { memory: string; seq: number; updated: boolean }[]
  skillRuns: { skill: string; revision: string; seq: number }[]
  skillsBuilt: { skill: string; revision: string; seq: number }[]
  skillActivations: { skill: string; revision: string; seq: number }[]
  connectors: { connector: string; tool: string; seq: number }[]
}

const noUsage: TaskUsage = {
  memoriesRead: [],
  memoriesWritten: [],
  skillRuns: [],
  skillsBuilt: [],
  skillActivations: [],
  connectors: [],
}

export type MemoryVersion = {
  seq: number
  at: string
  text: string
  source: { task?: string; incident?: string }
}

export type Memory = {
  id: string
  title: string
  kind: 'fact' | 'preference' | 'procedure'
  versions: MemoryVersion[]
  readBy: { task: string; seq: number; at: string; why: string }[]
}

export type ConnectorUse = { seq: number; at: string; task: string; tool: string; summary: string; record?: DnsRecordChange }

export type Connector = {
  id: string
  name: string
  provider: string
  tools: ConnectorTool[]
  scope: string
  manages?: { label: string; value: string }
  credential: {
    label: string
    storage: string
    status: 'stored' | 'awaiting'
    fingerprint?: string
    request?: string
  }
  configuredAt: string
  catalog: CatalogSource
  uses: ConnectorUse[]
}

export type SkillRevision = {
  revision: string
  seq: number
  at: string
  summary: string
  task?: string
  procedure: string[]
}

export type SkillSelfTest = {
  seq: number
  at: string
  revision: string
  tests: SelfTest[]
  authoredBy: string
  task: string
}

export type SkillUse = {
  seq: number
  at: string
  task?: string
  incident?: string
  input: string
  novelty: string
  revision: string
}

export type Incident = {
  id: string
  resource: string
  symptom: string
  detectedBy: string
  severity: 'high' | 'medium' | 'low'
  openedAt: string
  changes: TrailItem[]
  verification?: { seq: number; at: string; check: string; command: string; output: string }
  resolved?: { seq: number; at: string; summary: string }
  decision?: {
    requestId: string
    seq: number
    known: string[]
    uncertain: string[]
    question: string
    options: DecisionOption[]
    decided?: { optionId: string; label: string; seq: number; at: string }
  }
  relatedTasks: string[]
  skillRuns: { skill: string; revision: string; seq: number }[]
  trail: TrailItem[]
  lastAt: string
}

export type Credential = {
  requestId: string
  task: string
  label: string
  why: string
  destination: string
  storage: string
  scope: string
  fields: CredentialField[]
  requestedAt: string
  supplied?: { seq: number; at: string; fingerprint: string }
}

export type Skill = {
  id: string
  name: string
  purpose: string
  createdAt: string
  createdSeq: number
  /** Empty for skills that shipped with the operator rather than being built on this VPS. */
  fromTask: string
  origin: 'learned' | 'installed'
  foundational: boolean
  source?: string
  catalog: CatalogSource
  builtWith?: SkillRef
  /** Revision the operator currently runs. Empty until a committed revision is activated. */
  revision: string
  revisions: SkillRevision[]
  selfTests: SkillSelfTest[]
  activations: { revision: string; seq: number; at: string; task?: string; reason: string }[]
  uses: SkillUse[]
  verifications: {
    seq: number
    at: string
    task: string
    check: string
    command: string
    output: string
    matched: string
  }[]
}

export type Goal = {
  id: string
  text: string
  check: string
  /** Status of the last observation, not of the saved goal. The saved goal is active until dropped. */
  status: 'holding' | 'drift' | 'blocked' | 'unknown'
  /** Revision of the saved definition. Only agreed terms belong to it. */
  revision: number
  /** Delivery subgoal, when one was delegated. */
  subgoal?: string
  /** True for the featured case, whose records come from a static fixture with fixed UTC times. */
  featured?: boolean
  /** Set when an owner task created this goal. */
  task?: string
  observed?: string
  checkedAt?: string
  checkedSeq?: number
  command?: string
  output?: string
  createdAt: string
  createdSeq: number
  /** The owner's own words, when the goal came from an owner request. */
  asked?: string
  terms: GoalTerm[]
  /** Every check, oldest first. Each one ran in its own worker. */
  checks: GoalCheck[]
  questions: GoalQuestion[]
  dropped?: { seq: number; at: string }
}

export type GoalCheck = {
  seq: number
  at: string
  status: 'holding' | 'drift' | 'blocked'
  observed: string
  command: string
  output: string
}

export type GoalQuestion = {
  requestId: string
  question: string
  about: string[]
  options: DecisionOption[]
  seq: number
  at: string
  answer?: { text: string; optionId?: string; label?: string; seq: number; at: string }
}

export function openQuestion(g: Goal) {
  return g.dropped ? undefined : g.questions.find((q) => !q.answer)
}

export type Message = {
  seq: number
  at: string
  from: 'owner' | 'operator'
  text: string
  task?: string
}

export type CatalogConfig = {
  repo: string
  branch: string
  access: CatalogAccess
  commit: string
  by: 'install' | 'owner'
  seq: number
  at: string
}

export type Mission = { text: string; by: 'install' | 'owner'; seq: number; at: string }

export type Projection = {
  lastSeq: number
  /** Current mission; earlier versions are kept in missionHistory, newest last. */
  mission?: Mission
  missionHistory: Mission[]
  /** Current catalog source; earlier sources are kept, newest last. */
  catalog?: CatalogConfig
  catalogHistory: CatalogConfig[]
  ownerLeft?: { seq: number; at: string }
  tasks: Record<string, Task>
  taskOrder: string[]
  incidents: Record<string, Incident>
  incidentOrder: string[]
  credentials: Record<string, Credential>
  skills: Record<string, Skill>
  skillOrder: string[]
  memories: Record<string, Memory>
  memoryOrder: string[]
  connectors: Record<string, Connector>
  connectorOrder: string[]
  projects: Record<string, Project>
  projectOrder: string[]
  goals: Record<string, Goal>
  goalOrder: string[]
  messages: Message[]
  /** Linked fixture records for the featured goal. Not event-sourced. */
  featured?: FeaturedCase
}

const baseProjection: Projection = {
  lastSeq: 0,
  missionHistory: [],
  catalogHistory: [],
  tasks: {},
  taskOrder: [],
  incidents: {},
  incidentOrder: [],
  credentials: {},
  skills: {},
  skillOrder: [],
  memories: {},
  memoryOrder: [],
  connectors: {},
  connectorOrder: [],
  projects: {},
  projectOrder: [],
  goals: {},
  goalOrder: [],
  messages: [],
}

/** Projects the featured fixture into the same goal record the list and brief read. */
export function withFeatured(p: Projection, c: FeaturedCase): Projection {
  const g = c.goal
  const o = c.observation
  const goal: Goal = {
    id: g.id,
    text: g.text,
    check: g.check,
    status: o.status,
    revision: g.revision,
    subgoal: g.subgoal,
    featured: true,
    observed: `Mode ${o.measured}`,
    checkedAt: o.at,
    command: o.command,
    output: o.output,
    createdAt: g.createdAt,
    createdSeq: 0,
    asked: g.asked,
    terms: g.terms,
    checks: [],
    questions: [],
  }
  return { ...p, featured: c, goals: { ...p.goals, [g.id]: goal }, goalOrder: [g.id, ...p.goalOrder] }
}

export const emptyProjection: Projection = withFeatured(baseProjection, FEATURED_CASE)

/** Featured records a route id can resolve to. */
export function featuredRecord(p: Projection, id: string) {
  const c = p.featured
  if (!c) return undefined
  if (id === c.goal.id) return { kind: 'goal' as const, c }
  if (id === c.subgoal.id) return { kind: 'subgoal' as const, c }
  if (id === c.work.id || id === c.attempt.id) return { kind: 'work' as const, c }
  return undefined
}

const CASE_SEQ = 900_000

/**
 * Activity for the featured case, labelled by actor and action. Only harness MCP calls
 * carry a command; shell output stays in the attempt log.
 */
export function caseActivity(c: FeaturedCase, scope: 'goal' | 'work'): TrailItem[] {
  const a = c.actors
  const items: TrailItem[] = []
  const add = (i: Omit<TrailItem, 'seq'>) => items.push({ ...i, seq: CASE_SEQ + items.length })
  if (scope === 'goal') {
    add({ at: c.goal.createdAt, kind: 'message', actor: a.owner.label, title: 'Owner asked for the goal', detail: `\u201C${c.goal.asked}\u201D`, ref: c.goal.id })
    add({ at: c.goal.revisedAt, kind: 'step', actor: a.operator.label, title: `Operator saved revision ${c.goal.revision}`, detail: 'Saved the agreed terms only. Its own suggestions stay proposed.', ref: c.goal.id })
  }
  add({
    at: c.work.delegatedBy.at,
    kind: 'step',
    actor: a.operator.label,
    title: 'Operator delegated the subgoal',
    detail: `${c.subgoal.text} Bound to subgoal revision ${c.work.subgoalRevision}.`,
    ref: c.work.delegatedBy.run,
    link: { href: `/work/${c.work.id}`, label: c.work.title },
  })
  if (scope === 'work') {
    add({ at: c.attempt.scheduledAt, kind: 'step', actor: a.harness.label, title: `Harness scheduled the attempt on ${c.attempt.scheduler}`, detail: `Allocation ${c.attempt.allocation}`, ref: c.attempt.id })
    for (const call of c.attempt.calls.filter((x) => x.tool !== 'harness.submit_artifact')) {
      const title =
        call.tool === 'harness.read_brief'
          ? 'Worker read its brief'
          : call.tool === 'skills.list'
            ? 'Worker listed skills'
            : call.tool === 'skills.open'
              ? 'Worker opened skill instructions'
              : `Worker called ${call.tool}`
      const detail =
        call.tool === 'skills.list'
          ? 'Seeing a skill in this list does not mean its instructions were read.'
          : call.tool === 'skills.open'
            ? 'Read the instructions of write-shell-script.'
            : undefined
      add({ at: call.at, kind: 'step', actor: a.worker.label, title, detail, command: `${call.tool} ${call.input}`, output: call.output, ref: `MCP · ${call.tool}` })
    }
  }
  const submit = c.attempt.calls.find((x) => x.tool === 'harness.submit_artifact')
  if (submit)
    add({
      at: submit.at,
      kind: 'change',
      actor: a.worker.label,
      title: 'Worker submitted file',
      detail: `${c.artifact.filename} saved as ${c.artifact.id}`,
      command: `${submit.tool} ${submit.input}`,
      output: submit.output,
      tone: 'good',
      ref: c.artifact.id,
      link: { href: `/work/${c.work.id}#${c.artifact.id}`, label: c.artifact.filename },
    })
  add({ at: c.attempt.endedAt, kind: 'completed', actor: a.worker.label, title: `Worker exited with code ${c.attempt.exitCode}`, ref: c.attempt.id })
  add({
    at: c.service.startedAt,
    kind: 'step',
    actor: a.harness.label,
    title: `Harness started service ${c.service.name}`,
    detail: `Runs ${c.artifact.filename} (${c.artifact.id}). Still running after the worker exited.`,
    ref: c.service.id,
  })
  if (scope === 'goal') {
    const o = c.observation
    add({ at: o.changedAt, kind: 'change', actor: o.source.label, title: `Observer changed the mode to ${o.changedTo}`, detail: 'Deliberate drift, applied by the fixture observer to test the service.', ref: o.id })
    add({
      at: o.at,
      kind: 'verification',
      actor: o.source.label,
      title: 'Observer measured mode',
      detail: `${o.measured} on the target, ${o.sibling.mode} on the sibling.`,
      command: o.command,
      output: o.output,
      tone: 'good',
      ref: o.id,
      link: { href: `#${o.id}`, label: 'Open observation' },
    })
    const r = c.review
    add({
      at: r.at,
      kind: 'answer',
      actor: a.operator.label,
      title: 'Operator reviewed observation',
      detail: `\u201C${r.report}\u201D Started ${r.workersStarted} workers.`,
      ref: r.run,
      link: { href: `#${r.id}`, label: 'Open review' },
    })
  }
  return items
}

function withTask(p: Projection, id: string | undefined, fn: (t: Task) => Task): Projection {
  if (!id || !p.tasks[id]) return p
  return { ...p, tasks: { ...p.tasks, [id]: fn(p.tasks[id]) } }
}

function withIncident(
  p: Projection,
  id: string | undefined,
  fn: (i: Incident) => Incident,
): Projection {
  if (!id || !p.incidents[id]) return p
  return { ...p, incidents: { ...p.incidents, [id]: fn(p.incidents[id]) } }
}

function withSkill(p: Projection, id: string | undefined, fn: (s: Skill) => Skill): Projection {
  if (!id || !p.skills[id]) return p
  return { ...p, skills: { ...p.skills, [id]: fn(p.skills[id]) } }
}

function linkProject(p: Projection, projectId: string | undefined, taskId: string | undefined): Projection {
  const proj = projectId ? p.projects[projectId] : undefined
  if (!proj || !taskId || proj.relatedTasks.includes(taskId)) return p
  return { ...p, projects: { ...p.projects, [proj.id]: { ...proj, relatedTasks: [...proj.relatedTasks, taskId] } } }
}

function skillLink(id: string, revision: string, name?: string) {
  return { href: `/skills/${id}?rev=${revision}`, label: `${name ?? id} @ ${revision}` }
}

function usage(p: Projection, id: string | undefined, fn: (u: TaskUsage) => TaskUsage): Projection {
  return withTask(p, id, (t) => ({ ...t, used: fn(t.used) }))
}

function trail<T extends { trail: TrailItem[]; lastAt: string }>(item: TrailItem) {
  return (x: T): T => ({ ...x, trail: [...x.trail, item], lastAt: item.at })
}

/**
 * Pure, idempotent fold over the event log. The live view applies events one at a
 * time; history replay folds the whole log. Both go through this function, so
 * they cannot disagree about an outcome.
 */
export function apply(p: Projection, e: OperatorEvent): Projection {
  if (e.seq <= p.lastSeq) return p
  const next = reduce({ ...p, lastSeq: e.seq }, e)
  return next
}

export function replay(events: OperatorEvent[]): Projection {
  return events.reduce(apply, emptyProjection)
}

function reduce(p: Projection, e: OperatorEvent): Projection {
  const base = { seq: e.seq, at: e.at }
  switch (e.type) {
    case 'owner.left':
      return { ...p, ownerLeft: base }
    case 'mission.set': {
      const m: Mission = { ...e.data, ...base }
      return { ...p, mission: m, missionHistory: [...p.missionHistory, m] }
    }
    case 'catalog.configured': {
      const c: CatalogConfig = { ...e.data, ...base }
      return { ...p, catalog: c, catalogHistory: [...p.catalogHistory, c] }
    }
    case 'owner.message':
    case 'operator.message': {
      const msg: Message = {
        ...base,
        from: e.type === 'owner.message' ? 'owner' : 'operator',
        text: e.data.text,
        task: e.ref.task,
      }
      const withMsg = { ...p, messages: [...p.messages, msg] }
      return withTask(
        withMsg,
        e.ref.task,
        trail({
          ...base,
          kind: 'message',
          title: msg.from === 'owner' ? `You: ${msg.text}` : msg.text,
          routine: msg.from === 'operator',
        }),
      )
    }
    case 'goal.standing': {
      const gid = e.ref.goal
      if (!gid) return p
      const withGoal: Projection = {
        ...p,
        goals: {
          ...p.goals,
          [gid]: {
            id: gid,
            text: e.data.text,
            check: e.data.check,
            status: 'unknown',
            revision: 1,
            task: e.ref.task,
            createdAt: e.at,
            createdSeq: e.seq,
            asked: e.data.asked,
            terms: e.data.terms ?? [],
            checks: [],
            questions: [],
          },
        },
        goalOrder: [...p.goalOrder, gid],
      }
      return withTask(withGoal, e.ref.task, (t) => ({
        ...trail<Task>({ ...base, kind: 'step', title: 'Turned this into a standing check', command: e.data.check })(t),
        goal: gid,
      }))
    }
    case 'goal.checked': {
      const g = e.ref.goal ? p.goals[e.ref.goal] : undefined
      if (!g) return p
      const checkedTask = withTask(p, g.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'verification',
          title:
            e.data.status === 'holding'
              ? `Check: holding · ${e.data.observed}`
              : e.data.status === 'drift'
                ? `Check: drifted · ${e.data.observed}`
                : `Check: cannot hold · ${e.data.observed}`,
          command: e.data.command,
          output: e.data.output,
          tone: e.data.status === 'holding' ? 'good' : 'attention',
          routine: e.data.status === 'holding' && Boolean(p.goals[g.id]?.checkedSeq),
        })(t),
        goalState: { status: e.data.status, observed: e.data.observed, ...base },
      }))
      return {
        ...checkedTask,
        goals: {
          ...p.goals,
          [g.id]: {
            ...g,
            status: e.data.status,
            observed: e.data.observed,
            checkedAt: e.at,
            checkedSeq: e.seq,
            command: e.data.command,
            output: e.data.output,
            checks: [...g.checks, { ...base, ...e.data }],
          },
        },
      }
    }
    case 'goal.asked': {
      const g = e.ref.goal ? p.goals[e.ref.goal] : undefined
      if (!g || !e.ref.request || g.questions.some((q) => q.requestId === e.ref.request)) return p
      const q: GoalQuestion = { requestId: e.ref.request, ...e.data, ...base }
      const asked = withTask(p, g.task, trail<Task>({ ...base, kind: 'message', title: `Asked you about this goal: ${q.question}`, tone: 'attention' }))
      return { ...asked, goals: { ...asked.goals, [g.id]: { ...g, questions: [...g.questions, q] } } }
    }
    case 'goal.answered': {
      const g = e.ref.goal ? p.goals[e.ref.goal] : undefined
      const q = g?.questions.find((x) => x.requestId === e.ref.request)
      if (!g || !q || q.answer) return p
      const label = q.options.find((o) => o.id === e.data.optionId)?.label
      const terms = g.terms.map((t) => {
        const c = e.data.terms.find((x) => x.id === t.id)
        return c ? { ...t, status: c.status, value: c.value ?? t.value, origin: c.origin ?? t.origin } : t
      })
      const answered = withTask(p, g.task, trail<Task>({ ...base, kind: 'message', title: `You answered: ${label ?? e.data.text}` }))
      return {
        ...answered,
        goals: {
          ...answered.goals,
          [g.id]: {
            ...g,
            terms,
            questions: g.questions.map((x) => (x === q ? { ...x, answer: { text: e.data.text, optionId: e.data.optionId, label, ...base } } : x)),
          },
        },
      }
    }
    case 'task.received': {
      const id = e.ref.task
      if (!id) return p
      const task: Task = {
        id,
        title: e.data.title,
        source: e.data.source,
        horizon: e.data.horizon ?? 'short',
        receivedAt: e.at,
        incident: e.ref.incident,
        project: e.ref.project,
        plan: [],
        used: noUsage,
        trail: [{ ...base, kind: 'received', title: `Received: ${e.data.title}` }],
        lastAt: e.at,
      }
      const withT = linkProject(
        { ...p, tasks: { ...p.tasks, [id]: task }, taskOrder: [...p.taskOrder, id] },
        e.ref.project,
        id,
      )
      return withIncident(withT, e.ref.incident, (i) => ({
        ...i,
        relatedTasks: [...i.relatedTasks, id],
      }))
    }
    case 'task.understood':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'understood',
          title: 'Understood the goal',
          detail: e.data.interpretation,
        })(t),
        interpretation: e.data.interpretation,
        plan: e.data.plan,
      }))
    case 'task.step':
      return withTask(
        p,
        e.ref.task,
        trail({
          ...base,
          kind: 'step',
          title: e.data.summary,
          command: e.data.command,
          output: e.data.output,
          routine: e.data.routine,
        }),
      )
    case 'task.progress':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'step',
          title: `Checkpoint ${e.data.done} of ${e.data.total}: ${e.data.note}`,
        })(t),
        progress: { ...e.data, ...base },
      }))
    case 'task.answered':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({ ...base, kind: 'answer', title: 'Answered', detail: e.data.text })(t),
        answer: { text: e.data.text, ...base },
      }))
    case 'task.verification':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'verification',
          title:
            e.data.result === 'passed'
              ? `Verification passed${e.data.method === 'independent' ? ' (independent check)' : ''}`
              : 'Verification failed',
          detail: e.data.check,
          command: e.data.command,
          output: e.data.output,
          tone: e.data.result === 'passed' ? 'good' : 'bad',
        })(t),
        verification: { ...base, ...e.data },
      }))
    case 'task.waiting':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'waiting',
          title:
            e.data.on === 'credential'
              ? 'Paused: needs a credential'
              : e.data.on === 'decision'
                ? 'Paused: needs your decision'
                : 'Paused: waiting for your reply',
          tone: 'attention',
        })(t),
        waiting: { on: e.data.on, seq: e.seq },
      }))
    case 'task.resumed':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({ ...base, kind: 'resumed', title: 'Resumed', detail: e.data.reason })(t),
        waiting: undefined,
      }))
    case 'task.completed':
      return withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({ ...base, kind: 'completed', title: 'Finished', detail: e.data.summary })(t),
        completed: { ...base, summary: e.data.summary },
      }))
    case 'task.stopped': {
      const stopped = withTask(p, e.ref.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'stopped',
          title: t.horizon === 'standing' ? 'You dropped this goal. Checks stopped.' : 'Stopped by you',
          tone: 'attention',
        })(t),
        stopped: base,
        waiting: undefined,
      }))
      const gid = e.ref.task ? p.tasks[e.ref.task]?.goal : undefined
      if (!gid || !stopped.goals[gid]) return stopped
      return {
        ...stopped,
        goalOrder: stopped.goalOrder.filter((g) => g !== gid),
        goals: { ...stopped.goals, [gid]: { ...stopped.goals[gid], dropped: base } },
      }
    }
    case 'credential.requested': {
      const id = e.ref.request
      if (!id || !e.ref.task) return p
      const cred: Credential = {
        requestId: id,
        task: e.ref.task,
        ...e.data,
        requestedAt: e.at,
      }
      const withC = { ...p, credentials: { ...p.credentials, [id]: cred } }
      return withTask(withC, e.ref.task, (t) => ({
        ...trail<Task>({
          ...base,
          kind: 'credential',
          title: `Requested credential: ${e.data.label}`,
          detail: `Will be sent to ${e.data.destination}`,
        })(t),
        credentialRequest: id,
      }))
    }
    case 'credential.supplied': {
      const id = e.ref.request
      const cred = id ? p.credentials[id] : undefined
      if (!cred) return p
      const connectors = { ...p.connectors }
      for (const c of Object.values(connectors)) {
        if (c.credential.request === cred.requestId)
          connectors[c.id] = { ...c, credential: { ...c.credential, status: 'stored', fingerprint: e.data.fingerprint } }
      }
      const withC = {
        ...p,
        connectors,
        credentials: {
          ...p.credentials,
          [cred.requestId]: { ...cred, supplied: { ...base, fingerprint: e.data.fingerprint } },
        },
      }
      return withTask(
        withC,
        cred.task,
        trail({
          ...base,
          kind: 'credential',
          title: 'You supplied the credential',
          detail: `Stored in the operator vault. Fingerprint ${e.data.fingerprint}. Value never entered this log.`,
          tone: 'good',
        }),
      )
    }
    case 'incident.opened': {
      const id = e.ref.incident
      if (!id) return p
      const inc: Incident = {
        id,
        ...e.data,
        openedAt: e.at,
        changes: [],
        relatedTasks: [],
        skillRuns: [],
        trail: [
          { ...base, kind: 'opened', title: `Detected: ${e.data.symptom}`, detail: e.data.detectedBy },
        ],
        lastAt: e.at,
      }
      return {
        ...p,
        incidents: { ...p.incidents, [id]: inc },
        incidentOrder: [...p.incidentOrder, id],
      }
    }
    case 'incident.step': {
      const item: TrailItem = {
        ...base,
        kind: e.data.kind === 'change' ? 'change' : e.data.kind === 'diagnose' ? 'diagnose' : 'step',
        title: e.data.summary,
        command: e.data.command,
        output: e.data.output,
        routine: e.data.kind === 'routine',
        skill: e.data.skill,
        link: e.data.skill
          ? skillLink(e.data.skill.id, e.data.skill.revision, p.skills[e.data.skill.id]?.name)
          : undefined,
      }
      return withIncident(p, e.ref.incident, (i) => ({
        ...trail<Incident>(item)(i),
        changes: e.data.kind === 'change' ? [...i.changes, item] : i.changes,
      }))
    }
    case 'incident.verified':
      return withIncident(p, e.ref.incident, (i) => ({
        ...trail<Incident>({
          ...base,
          kind: 'verification',
          title: 'Recovery verified',
          detail: e.data.check,
          command: e.data.command,
          output: e.data.output,
          tone: 'good',
        })(i),
        verification: { ...base, ...e.data },
      }))
    case 'incident.resolved':
      return withIncident(p, e.ref.incident, (i) => ({
        ...trail<Incident>({
          ...base,
          kind: 'resolved',
          title: 'Resolved',
          detail: e.data.summary,
          tone: 'good',
        })(i),
        resolved: { ...base, summary: e.data.summary },
      }))
    case 'incident.decision_needed':
      return withIncident(p, e.ref.incident, (i) => ({
        ...trail<Incident>({
          ...base,
          kind: 'decision',
          title: 'Needs your decision',
          detail: e.data.question,
          tone: 'attention',
        })(i),
        decision: { requestId: e.ref.request ?? '', seq: e.seq, ...e.data },
      }))
    case 'incident.decided':
      return withIncident(p, e.ref.incident, (i) => ({
        ...trail<Incident>({
          ...base,
          kind: 'decision',
          title: `You decided: ${e.data.label}`,
          tone: 'good',
        })(i),
        decision: i.decision
          ? { ...i.decision, decided: { ...e.data, ...base } }
          : i.decision,
      }))
    case 'skill.installed': {
      const id = e.ref.skill
      if (!id) return p
      const skill: Skill = {
        id,
        name: e.data.name,
        purpose: e.data.purpose,
        createdAt: e.at,
        createdSeq: e.seq,
        fromTask: '',
        origin: 'installed',
        foundational: e.data.foundational,
        source: e.data.source,
        catalog: e.data.catalog,
        revision: e.data.revision,
        revisions: [
          { revision: e.data.revision, ...base, summary: `Installed from ${e.data.source}`, procedure: e.data.procedure },
        ],
        selfTests: [],
        activations: [{ revision: e.data.revision, ...base, reason: 'Active from install' }],
        uses: [],
        verifications: [],
      }
      return { ...p, skills: { ...p.skills, [id]: skill }, skillOrder: [...p.skillOrder, id] }
    }
    case 'skill.created': {
      const id = e.ref.skill
      if (!id) return p
      const skill: Skill = {
        id,
        name: e.data.name,
        purpose: e.data.purpose,
        createdAt: e.at,
        createdSeq: e.seq,
        fromTask: e.data.fromTask,
        origin: 'learned',
        foundational: false,
        builtWith: e.data.builtWith,
        catalog: e.data.catalog,
        revision: '',
        revisions: [
          { revision: e.data.revision, ...base, summary: 'First version', task: e.data.fromTask, procedure: e.data.procedure },
        ],
        selfTests: [],
        activations: [],
        uses: [],
        verifications: [],
      }
      const withS = { ...p, skills: { ...p.skills, [id]: skill }, skillOrder: [...p.skillOrder, id] }
      const withT = withTask(
        withS,
        e.data.fromTask,
        trail({
          ...base,
          kind: 'skill',
          title: `Built a new skill: ${e.data.name} @ ${e.data.revision}`,
          detail: `Committed to ${e.data.catalog.path}. Not active until it passes its tests.`,
          link: skillLink(id, e.data.revision, e.data.name),
        }),
      )
      return usage(withT, e.data.fromTask, (u) => ({
        ...u,
        skillsBuilt: [...u.skillsBuilt, { skill: id, revision: e.data.revision, seq: e.seq }],
      }))
    }
    case 'skill.revised': {
      const withS = withSkill(p, e.ref.skill, (s) => ({
        ...s,
        revisions: [
          ...s.revisions,
          { revision: e.data.revision, ...base, summary: e.data.summary, task: e.data.task, procedure: e.data.procedure },
        ],
      }))
      return withTask(
        withS,
        e.data.task,
        trail({ ...base, kind: 'skill', title: `Committed skill revision ${e.data.revision}`, detail: e.data.summary }),
      )
    }
    case 'skill.activated': {
      const s = e.ref.skill ? p.skills[e.ref.skill] : undefined
      if (!s) return p
      const withS = withSkill(p, s.id, (x) => ({
        ...x,
        revision: e.data.revision,
        activations: [...x.activations, { revision: e.data.revision, ...base, task: e.data.task, reason: e.data.reason }],
      }))
      const withT = withTask(
        withS,
        e.data.task,
        trail({
          ...base,
          kind: 'skill',
          title: `Activated ${s.name} @ ${e.data.revision}`,
          detail: e.data.reason,
          tone: 'good',
          link: skillLink(s.id, e.data.revision, s.name),
        }),
      )
      return usage(withT, e.data.task, (u) => ({
        ...u,
        skillActivations: [...u.skillActivations, { skill: s.id, revision: e.data.revision, seq: e.seq }],
      }))
    }
    case 'project.registered': {
      const id = e.ref.project
      if (!id) return p
      const project: Project = {
        id,
        ...e.data,
        registeredAt: e.at,
        registeredSeq: e.seq,
        relatedTasks: [],
      }
      const withP = linkProject(
        {
          ...p,
          projects: { ...p.projects, [id]: project },
          projectOrder: p.projects[id] ? p.projectOrder : [...p.projectOrder, id],
        },
        id,
        e.ref.task,
      )
      return withTask(
        withP,
        e.ref.task,
        (t) => ({
          ...trail<Task>({
            ...base,
            kind: 'skill',
            title: `Registered project: ${e.data.name}`,
            detail: `Definition at ${e.data.catalog.path}`,
            link: { href: `/inspect/projects/${id}`, label: e.data.name },
          })(t),
          project: t.project ?? id,
        }),
      )
    }
    case 'memory.written': {
      const id = e.ref.memory
      if (!id) return p
      const prev = p.memories[id]
      const version: MemoryVersion = { ...base, text: e.data.text, source: { task: e.ref.task, incident: e.ref.incident } }
      const mem: Memory = prev
        ? { ...prev, title: e.data.title, kind: e.data.kind, versions: [...prev.versions, version] }
        : { id, title: e.data.title, kind: e.data.kind, versions: [version], readBy: [] }
      const withM = {
        ...p,
        memories: { ...p.memories, [id]: mem },
        memoryOrder: prev ? p.memoryOrder : [...p.memoryOrder, id],
      }
      const withT = withTask(
        withM,
        e.ref.task,
        trail({ ...base, kind: 'skill', title: `${prev ? 'Updated' : 'Wrote'} memory: ${e.data.title}`, detail: e.data.text, routine: true }),
      )
      const withI = withIncident(
        withT,
        e.ref.incident,
        trail({ ...base, kind: 'skill', title: `${prev ? 'Updated' : 'Wrote'} memory: ${e.data.title}`, detail: e.data.text, routine: true }),
      )
      return usage(withI, e.ref.task, (u) => ({
        ...u,
        memoriesWritten: [...u.memoriesWritten, { memory: id, seq: e.seq, updated: Boolean(prev) }],
      }))
    }
    case 'memory.read': {
      const mem = e.ref.memory ? p.memories[e.ref.memory] : undefined
      if (!mem) return p
      const withM = {
        ...p,
        memories: {
          ...p.memories,
          [mem.id]: { ...mem, readBy: [...mem.readBy, { task: e.data.task, ...base, why: e.data.why }] },
        },
      }
      const withT = withTask(
        withM,
        e.data.task,
        trail({ ...base, kind: 'skill', title: `Read memory: ${mem.title}`, detail: e.data.why, routine: true }),
      )
      return usage(withT, e.data.task, (u) => ({
        ...u,
        memoriesRead: [...u.memoriesRead, { memory: mem.id, seq: e.seq, why: e.data.why }],
      }))
    }
    case 'connector.configured': {
      const id = e.ref.connector
      if (!id) return p
      const supplied = e.data.credential.request ? p.credentials[e.data.credential.request]?.supplied : undefined
      const connector: Connector = {
        id,
        name: e.data.name,
        provider: e.data.provider,
        tools: e.data.tools,
        scope: e.data.scope,
        manages: e.data.manages,
        credential: {
          label: e.data.credential.label,
          storage: e.data.credential.storage,
          request: e.data.credential.request,
          fingerprint: e.data.credential.fingerprint ?? supplied?.fingerprint,
          status: e.data.credential.fingerprint || supplied ? 'stored' : 'awaiting',
        },
        configuredAt: e.at,
        catalog: e.data.catalog,
        uses: [],
      }
      return {
        ...p,
        connectors: { ...p.connectors, [id]: connector },
        connectorOrder: p.connectors[id] ? p.connectorOrder : [...p.connectorOrder, id],
      }
    }
    case 'connector.used': {
      const c = e.ref.connector ? p.connectors[e.ref.connector] : undefined
      if (!c) return p
      const withC = {
        ...p,
        connectors: { ...p.connectors, [c.id]: { ...c, uses: [...c.uses, { ...base, ...e.data }] } },
      }
      const r = e.data.record
      const withT = withTask(
        withC,
        e.data.task,
        trail({
          ...base,
          kind: 'change',
          title: `${c.name}: ${e.data.summary}`,
          command: `${c.id.replace(/^c-/, '')}.${e.data.tool}`,
          output: r ? `${r.change} ${r.name}.${r.zone} ${r.type} ${r.value} ttl=${r.ttl}` : undefined,
        }),
      )
      return usage(withT, e.data.task, (u) => ({
        ...u,
        connectors: [...u.connectors, { connector: c.id, tool: e.data.tool, seq: e.seq }],
      }))
    }
    case 'skill.self_tested': {
      const passed = e.data.tests.filter((t) => t.passed).length
      const withS = withSkill(p, e.ref.skill, (s) => ({ ...s, selfTests: [...s.selfTests, { ...base, ...e.data }] }))
      const name = e.ref.skill ? p.skills[e.ref.skill]?.name : undefined
      return withTask(
        withS,
        e.data.task,
        trail({
          ...base,
          kind: 'skill',
          title: `Revision ${e.data.revision} passed its own tests (${passed}/${e.data.tests.length})`,
          detail: `Tests ${e.data.authoredBy}.`,
          link: e.ref.skill ? skillLink(e.ref.skill, e.data.revision, name) : undefined,
        }),
      )
    }
    case 'skill.used': {
      const skillId = e.ref.skill
      if (!skillId) return p
      const withS = withSkill(p, skillId, (s) => ({ ...s, uses: [...s.uses, { ...base, ...e.data }] }))
      const name = p.skills[skillId]?.name
      const item: TrailItem = {
        ...base,
        kind: 'skill',
        title: `Ran skill: ${name ?? skillId} @ ${e.data.revision}`,
        detail: e.data.novelty,
        link: skillLink(skillId, e.data.revision, name),
        skill: { id: skillId, revision: e.data.revision },
      }
      const run = { skill: skillId, revision: e.data.revision, seq: e.seq }
      const withT = withTask(withS, e.data.task, (t) => ({
        ...trail<Task>(item)(t),
        skillUsed: skillId,
        used: { ...t.used, skillRuns: [...t.used.skillRuns, run] },
      }))
      return withIncident(withT, e.data.incident, (i) => ({
        ...trail<Incident>(item)(i),
        skillRuns: [...i.skillRuns, run],
      }))
    }
    case 'skill.verified':
      return withSkill(p, e.ref.skill, (s) => ({
        ...s,
        verifications: [...s.verifications, { ...base, ...e.data }],
      }))
    default:
      return p
  }
}

export type OutcomeKey =
  | 'verified'
  | 'failed'
  | 'stopped'
  | 'needs-you'
  | 'unverified'
  | 'working'
  | 'resolved'
  | 'mitigating'
  | 'investigating'
  | 'holding'
  | 'drift'

export type Outcome = { key: OutcomeKey; label: string; seq: number; why: string }

function waitingOutcome(t: Task, prefix = ''): Outcome {
  const w = t.waiting!
  const what = w.on === 'credential' ? 'a credential' : w.on === 'decision' ? 'your decision' : 'your reply'
  return { key: 'needs-you', label: `${prefix}Needs ${what}`, seq: w.seq, why: 'Paused until you act.' }
}

/**
 * Standing tasks never finish. Their verdict is the latest check of their goal.
 * Blocked means the operator cannot keep the goal true without the owner.
 */
function standingOutcome(t: Task): Outcome {
  if (t.stopped) return { key: 'stopped', label: 'Goal dropped', seq: t.stopped.seq, why: 'You stopped keeping this goal.' }
  if (t.waiting) return waitingOutcome(t)
  const g = t.goalState
  if (!g) {
    const last = t.trail[t.trail.length - 1]
    return { key: 'working', label: 'Setting up the check', seq: last?.seq ?? 0, why: last?.title ?? '' }
  }
  if (g.status === 'holding') return { key: 'holding', label: 'Holding', seq: g.seq, why: g.observed }
  if (g.status === 'drift') return { key: 'drift', label: 'Drifted, correcting', seq: g.seq, why: g.observed }
  return { key: 'needs-you', label: 'Cannot hold, needs you', seq: g.seq, why: g.observed }
}

/**
 * Outcome is decided by evidence precedence, never by which event arrived last.
 * An answer that lands after its verification (as happens on reconnect) cannot
 * downgrade a verified task.
 */
export function taskOutcome(t: Task): Outcome {
  if (t.horizon === 'standing') return standingOutcome(t)
  if (t.stopped) return { key: 'stopped', label: 'Stopped', seq: t.stopped.seq, why: 'You stopped this task.' }
  if (t.verification?.result === 'failed')
    return { key: 'failed', label: 'Verification failed', seq: t.verification.seq, why: t.verification.check }
  if (t.verification?.result === 'passed')
    return {
      key: 'verified',
      label: t.verification.method === 'independent' ? 'Verified independently' : 'Verified',
      seq: t.verification.seq,
      why: t.verification.check,
    }
  if (t.waiting)
    return {
      key: 'needs-you',
      label:
        t.waiting.on === 'credential'
          ? 'Needs a credential'
          : t.waiting.on === 'decision'
            ? 'Needs your decision'
            : 'Needs your reply',
      seq: t.waiting.seq,
      why: 'Paused until you act.',
    }
  if (t.answer)
    return {
      key: 'unverified',
      label: 'Answered, not yet verified',
      seq: t.answer.seq,
      why: 'The operator has an answer but has not checked it yet.',
    }
  const last = t.trail[t.trail.length - 1]
  if (t.horizon === 'long' && t.progress)
    return {
      key: 'working',
      label: `Running · ${t.progress.done} of ${t.progress.total}`,
      seq: t.progress.seq,
      why: t.progress.note,
    }
  return { key: 'working', label: t.horizon === 'long' ? 'Running' : 'Working', seq: last?.seq ?? 0, why: last?.title ?? '' }
}

export function incidentOutcome(i: Incident): Outcome {
  if (i.resolved)
    return {
      key: 'resolved',
      label: i.verification ? 'Resolved, recovery verified' : 'Resolved',
      seq: i.verification?.seq ?? i.resolved.seq,
      why: i.verification?.check ?? i.resolved.summary,
    }
  if (i.decision && !i.decision.decided)
    return { key: 'needs-you', label: 'Needs your decision', seq: i.decision.seq, why: i.decision.question }
  if (i.decision?.decided)
    return {
      key: 'mitigating',
      label: 'Applying your decision',
      seq: i.decision.decided.seq,
      why: i.decision.decided.label,
    }
  return { key: 'investigating', label: 'Investigating', seq: i.trail[0]?.seq ?? 0, why: i.symptom }
}

export function isTaskFinished(t: Task) {
  if (t.horizon === 'standing') return Boolean(t.stopped)
  return Boolean(t.stopped || t.completed || t.verification)
}

/** Compact fingerprint of everything the owner sees as a verdict. */
export function verdictDigest(p: Projection) {
  const tasks = p.taskOrder.map((id) => `${id}:${taskOutcome(p.tasks[id]).key}`)
  const incidents = p.incidentOrder.map((id) => `${id}:${incidentOutcome(p.incidents[id]).key}`)
  const goals = p.goalOrder.map((id) => `${id}:${p.goals[id].status}`)
  return [p.lastSeq, ...tasks, ...incidents, ...goals].join('|')
}
