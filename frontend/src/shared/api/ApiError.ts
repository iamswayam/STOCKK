export type ApiErrorKind = 'problem' | 'network';

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly title: string;
  readonly detail: string;
  readonly status: number | null;
  readonly code: string | null;
  readonly requestId: string | null;

  constructor(options: {
    kind: ApiErrorKind;
    title: string;
    detail: string;
    status: number | null;
    code?: string | null;
    requestId?: string | null;
  }) {
    super(options.detail);
    this.name = 'ApiError';
    this.kind = options.kind;
    this.title = options.title;
    this.detail = options.detail;
    this.status = options.status;
    this.code = options.code ?? null;
    this.requestId = options.requestId ?? null;
  }

  static network(): ApiError {
    return new ApiError({
      kind: 'network',
      title: 'Connection problem',
      detail: 'STOCKK could not reach the local service. Check that the backend is running.',
      status: null,
    });
  }

  static fromResponse(response: Response, problem: unknown): ApiError {
    const record = isRecord(problem) ? problem : {};
    return new ApiError({
      kind: 'problem',
      title: stringField(record, 'title') ?? response.statusText ?? 'Request failed',
      detail: stringField(record, 'detail') ?? `The request failed with status ${response.status}.`,
      status: response.status,
      code: stringField(record, 'code'),
      requestId: stringField(record, 'request_id'),
    });
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function stringField(record: Record<string, unknown>, key: string): string | null {
  const value = record[key];
  return typeof value === 'string' ? value : null;
}
