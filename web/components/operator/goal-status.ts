import type { Goal } from '@/lib/operator/project'
import { clock, utcClock } from '@/lib/operator/format'

/** The saved goal's own status, separate from what the last observation saw. */
export function goalHeadline(g: Goal) {
  return `${g.dropped ? 'Dropped' : 'Active'} · Standing · Revision ${g.revision}`
}

/** Fixture goals carry fixed UTC times. */
export function goalClock(g: Goal, iso: string) {
  return g.featured ? utcClock(iso) : clock(iso)
}

export const goalTone: Record<Goal['status'], string> = {
  holding: 'bg-verified',
  drift: 'bg-attention',
  blocked: 'bg-destructive',
  unknown: 'bg-muted-foreground',
}

export const goalWord: Record<Goal['status'], string> = {
  holding: 'Holding',
  drift: 'Drifted',
  blocked: 'Blocked',
  unknown: 'Not checked',
}

export const goalText: Record<Goal['status'], string> = {
  holding: 'text-verified',
  drift: 'text-attention',
  blocked: 'text-destructive',
  unknown: 'text-muted-foreground',
}
