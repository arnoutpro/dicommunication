import { prettyPrintFhir } from './parser';

export type OutcomeSeverity = 'fatal' | 'error' | 'warning' | 'information';

export interface OutcomeIssue {
  severity: OutcomeSeverity;
  code: string;
  diagnostics: string;
  expression?: string;
}

export interface OutcomeOptions extends OutcomeIssue {
  /** Further issues after the first, e.g. one per validation error. */
  extraIssues?: OutcomeIssue[];
}

function toIssue(opts: OutcomeIssue): Record<string, unknown> {
  const issue: Record<string, unknown> = {
    severity: opts.severity,
    code: opts.code || 'informational',
    diagnostics: opts.diagnostics.trim() || 'No diagnostics provided',
  };
  if (opts.expression?.trim()) issue.expression = [opts.expression.trim()];
  return issue;
}

/** Build a minimal OperationOutcome (ACK analogue for FHIR), one issue[] entry per problem. */
export function buildOperationOutcome(opts: OutcomeOptions): string {
  return prettyPrintFhir({
    resourceType: 'OperationOutcome',
    issue: [toIssue(opts), ...(opts.extraIssues ?? []).map(toIssue)],
  });
}
