import React, {useEffect, useMemo, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

const configuredApi = import.meta.env.VITE_API_BASE_URL?.trim();
const API = (configuredApi || (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '')).replace(/\/+$/, '');
const REQUEST_TIMEOUT_MS = 60_000;

type User = {
  id: number;
  username: string;
  full_name: string;
  role: 'STUDENT' | 'TEACHER';
};

type Level = {
  id: number;
  level_number: number;
  title: string;
  description: string;
  lesson_count: number;
};

type LessonListItem = {
  id: number;
  lesson_number: number;
  title: string;
  summary?: string;
  is_unlocked: boolean;
  is_completed: boolean;
};

type Submission = {
  id: number;
  exercise_id?: number;
  assignment_id?: number;
  source_code: string;
  submitted_at: string;
  status: string;
  score: number | null;
  teacher_comment?: string | null;
  is_grade_locked?: boolean;
};

type LessonExample = {
  id: number;
  title: string;
  example_type?: string;
  objective?: string;
  situation?: string;
  source_code: string;
  sample_input?: unknown;
  expected_output?: unknown;
  explanation?: unknown;
  concepts?: unknown;
  extension_question?: string;
  order_index?: number;
};

type Exercise = {
  id: number;
  title: string;
  exercise_type: string;
  description?: string;
  input_description?: unknown;
  output_description?: unknown;
  constraints?: unknown;
  sample_inputs?: unknown;
  sample_outputs?: unknown;
  starter_code?: string;
  hints?: unknown;
  difficulty?: string;
  max_score?: number;
  retry_policy?: string;
  is_required?: boolean;
  order_index?: number;
  submission?: Submission | null;
};

type LessonSource = {
  id: number;
  lesson_id?: number;
  lesson_title?: string;
  lesson_number?: number;
  level_number?: number;
  title: string;
  publisher?: string;
  author?: string;
  url: string;
  source_type?: string;
  python_version?: string;
  license?: string;
  accessed_at?: string;
  last_checked_at?: string | null;
  is_primary_source?: boolean;
  is_active?: boolean;
  status?: string;
  check_status?: string;
  is_reachable?: boolean;
};

type Lesson = {
  id: number;
  level_id: number;
  level_number?: number;
  lesson_number: number;
  title: string;
  summary?: string;
  description?: string;
  python_version?: string;
  estimated_duration?: string | number;
  duration_minutes?: number;
  difficulty?: string;
  prerequisites?: unknown;
  updated_at?: string;
  approval_status?: string;
  content_status?: string;
  objectives?: unknown;
  theory_content?: unknown;
  remember_notes?: unknown;
  common_mistakes?: unknown;
  lesson_summary?: unknown;
  recap?: unknown;
  examples?: LessonExample[];
  exercises?: Exercise[];
  sources?: LessonSource[];
  assignment?: Exercise;
  submission?: Submission | null;
  example_code?: string;
  example_output?: string;
};

type ApiRecord = Record<string, unknown>;

async function call<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  if (!API) {
    throw new Error('Bản demo chưa được kết nối với máy chủ. Vui lòng báo cho người quản trị.');
  }

  const token = localStorage.getItem('token');
  const normalizedMethod = method.toUpperCase();
  const attempts = normalizedMethod === 'GET' ? 2 : 1;

  for (let attempt = 0; attempt < attempts; attempt += 1) {
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    try {
      const response = await fetch(API + path, {
        method: normalizedMethod,
        signal: controller.signal,
        headers: {
          'Content-Type': 'application/json',
          ...(token ? {Authorization: `Bearer ${token}`} : {}),
        },
        body: body === undefined ? undefined : JSON.stringify(body),
      });

      const raw = await response.text();
      let data: unknown = {};
      if (raw) {
        try {
          data = JSON.parse(raw);
        } catch {
          data = {detail: raw};
        }
      }

      const coldStartResponse = [502, 503, 504].includes(response.status);
      if (!response.ok && coldStartResponse && attempt + 1 < attempts) {
        continue;
      }
      if (!response.ok) {
        const error = data as {detail?: string | {message?: string}; message?: string};
        const detail = typeof error.detail === 'string' ? error.detail : error.detail?.message;
        if (coldStartResponse) {
          throw new Error('Máy chủ đang khởi động hoặc tạm bận. Bạn vui lòng thử lại sau ít phút.');
        }
        throw new Error(detail || error.message || 'Yêu cầu chưa hoàn tất. Bạn vui lòng thử lại.');
      }
      return data as T;
    } catch (caught) {
      const isTimeout = controller.signal.aborted;
      const isNetworkError = caught instanceof TypeError;
      if ((isTimeout || isNetworkError) && attempt + 1 < attempts) {
        continue;
      }
      if (isTimeout) {
        throw new Error('Máy chủ phản hồi hơi lâu. Bạn vui lòng thử lại sau ít phút.');
      }
      if (isNetworkError) {
        throw new Error('Chưa thể kết nối với máy chủ. Hãy kiểm tra mạng rồi thử lại nhé.');
      }
      throw caught;
    } finally {
      window.clearTimeout(timeoutId);
    }
  }

  throw new Error('Yêu cầu chưa hoàn tất. Bạn vui lòng thử lại.');
}

function displayText(value: unknown, fallback = 'Chưa cập nhật'): string {
  if (value === null || value === undefined || value === '') return fallback;
  if (Array.isArray(value)) return value.map(item => displayText(item, '')).filter(Boolean).join('\n');
  if (typeof value === 'object') return JSON.stringify(value, null, 2);
  return String(value);
}

function listValues(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value.map(item => displayText(item, '')).filter(Boolean);
  }
  if (typeof value !== 'string') return value === null || value === undefined ? [] : [String(value)];
  const clean = value.trim();
  if (!clean) return [];
  if (clean.startsWith('[')) {
    try {
      return listValues(JSON.parse(clean));
    } catch {
      // The value is plain lesson text, not JSON.
    }
  }
  const lines = clean
    .split(/\r?\n/)
    .map(line => line.replace(/^\s*(?:[-*•]|\d+[.)])\s*/, '').trim())
    .filter(Boolean);
  return lines.length > 1 ? lines : [clean];
}

function collection<T>(value: unknown): T[] {
  if (Array.isArray(value)) return value as T[];
  if (value && typeof value === 'object') {
    const record = value as {items?: unknown; data?: unknown; results?: unknown};
    const nested = record.items ?? record.data ?? record.results;
    if (Array.isArray(nested)) return nested as T[];
  }
  return [];
}

function formatDate(value?: string | null, includeTime = false): string {
  if (!value) return 'Chưa kiểm tra';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    ...(includeTime ? {hour: '2-digit', minute: '2-digit'} : {}),
  }).format(date);
}

function dateInputValue(value?: string): string {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value.slice(0, 10);
  return date.toISOString().slice(0, 10);
}

function safeExternalUrl(value?: string): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' ? url.toString() : null;
  } catch {
    return null;
  }
}

function SafeSourceLink({source}: {source: LessonSource}) {
  const href = safeExternalUrl(source.url);
  if (!href) {
    return (
      <span className="unsafe-link" title="Liên kết phải dùng giao thức HTTPS">
        {source.title} · liên kết chưa an toàn
      </span>
    );
  }
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="external-link">
      {source.title}
      <span aria-hidden="true"> ↗</span>
      <span className="sr-only"> (mở trong tab mới)</span>
    </a>
  );
}

function Notice({children, tone = 'info'}: {children: React.ReactNode; tone?: 'info' | 'success' | 'error'}) {
  return (
    <div className={`notice notice-${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  );
}

function Spinner({label = 'Đang tải dữ liệu...'}: {label?: string}) {
  return (
    <div className="loading" role="status">
      <span className="spinner" aria-hidden="true" />
      {label}
    </div>
  );
}

function Login({onLogin}: {onLogin: (user: User) => void}) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  return (
    <main className="auth">
      <section aria-labelledby="login-heading">
        <span className="logo" aria-hidden="true">🐍</span>
        <p className="eyebrow">PYTHON SCHOOL</p>
        <h1 id="login-heading">Chào mừng em trở lại</h1>
        <p>Học Python từng bước, thật vui và dễ hiểu.</p>
        <form
          onSubmit={async event => {
            event.preventDefault();
            setBusy(true);
            setError('');
            try {
              const data = await call<{access_token: string; user: User}>('/auth/login', 'POST', {username, password});
              localStorage.setItem('token', data.access_token);
              onLogin(data.user);
            } catch (caught) {
              setError((caught as Error).message);
            } finally {
              setBusy(false);
            }
          }}
        >
          <label>
            Tên đăng nhập
            <input autoComplete="username" value={username} onChange={event => setUsername(event.target.value)} required />
          </label>
          <label>
            Mật khẩu
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={event => setPassword(event.target.value)}
              required
            />
          </label>
          {error && <Notice tone="error">{error}</Notice>}
          <button type="submit" disabled={busy}>{busy ? 'Đang đăng nhập...' : 'Đăng nhập'}</button>
        </form>
        <small>Dùng tài khoản được giáo viên hoặc người quản trị cung cấp.</small>
      </section>
    </main>
  );
}

function SiteFooter() {
  return (
    <footer className="site-footer">
      <span>© 2026 Python School · Bản demo giáo dục</span>
      <nav aria-label="Thông tin pháp lý">
        <a href="/privacy">Quyền riêng tư</a>
        <a href="/terms">Điều khoản sử dụng</a>
      </nav>
    </footer>
  );
}

function LegalPage({page}: {page: 'privacy' | 'terms'}) {
  const isPrivacy = page === 'privacy';
  return (
    <>
      <header className="public-header">
        <a className="brand" href="/">
          <span aria-hidden="true">🐍</span> Python School
        </a>
        <a href="/">Về trang đăng nhập</a>
      </header>
      <main className="legal-page">
        <p className="eyebrow">THÔNG TIN PUBLIC DEMO</p>
        <h1>{isPrivacy ? 'Chính sách quyền riêng tư' : 'Điều khoản sử dụng'}</h1>
        <p className="legal-updated">Cập nhật ngày 24/07/2026</p>
        {isPrivacy ? (
          <>
            <section>
              <h2>Dữ liệu được xử lý</h2>
              <p>
                Bản demo có thể xử lý thông tin tài khoản, tiến độ học, mã nguồn bài làm,
                điểm số và nhận xét cần thiết để cung cấp trải nghiệm học tập.
              </p>
            </section>
            <section>
              <h2>Cách dữ liệu được sử dụng</h2>
              <p>
                Dữ liệu chỉ phục vụ đăng nhập, hiển thị nội dung khóa học, lưu bài làm,
                theo dõi tiến độ và hỗ trợ giáo viên chấm bài. Bản demo không bán dữ liệu cá nhân.
              </p>
            </section>
            <section>
              <h2>Lưu trữ trên thiết bị</h2>
              <p>
                Sau khi đăng nhập, trình duyệt lưu mã phiên trong bộ nhớ cục bộ để duy trì phiên làm việc.
                Bạn có thể xóa mã này bằng cách đăng xuất hoặc xóa dữ liệu trang trong trình duyệt.
              </p>
            </section>
            <section>
              <h2>Lựa chọn của bạn</h2>
              <p>
                Không nhập dữ liệu nhạy cảm vào bài làm. Nếu cần xem, sửa hoặc xóa dữ liệu,
                hãy liên hệ người đã cấp tài khoản hoặc đơn vị đang vận hành bản demo.
              </p>
            </section>
          </>
        ) : (
          <>
            <section>
              <h2>Mục đích sử dụng</h2>
              <p>
                Python School là bản demo phục vụ học tập và đánh giá sản phẩm. Chỉ sử dụng
                tài khoản bạn được phép dùng và không cố truy cập dữ liệu của người khác.
              </p>
            </section>
            <section>
              <h2>Nội dung và bài làm</h2>
              <p>
                Bạn chịu trách nhiệm với mã nguồn mình gửi. Không nộp bí mật, dữ liệu cá nhân,
                mã độc hoặc nội dung vi phạm quyền của bên thứ ba.
              </p>
            </section>
            <section>
              <h2>Tính sẵn sàng</h2>
              <p>
                Đây là môi trường demo nên dịch vụ có thể thay đổi, tạm dừng hoặc mất dữ liệu.
                Không dùng bản demo cho công việc quan trọng hay dữ liệu cần lưu trữ lâu dài.
              </p>
            </section>
            <section>
              <h2>Chấp nhận điều khoản</h2>
              <p>
                Khi tiếp tục sử dụng, bạn đồng ý tuân thủ các điều khoản này. Nếu không đồng ý,
                hãy ngừng sử dụng và liên hệ đơn vị cấp tài khoản khi cần hỗ trợ.
              </p>
            </section>
          </>
        )}
      </main>
    </>
  );
}

function Header({
  user,
  teacherView,
  onTeacherView,
}: {
  user: User;
  teacherView?: 'submissions' | 'sources';
  onTeacherView?: (view: 'submissions' | 'sources') => void;
}) {
  return (
    <header className="site-header">
      <a className="brand" href="/">
        <span aria-hidden="true">🐍</span> Python School
      </a>
      {user.role === 'TEACHER' ? (
        <nav aria-label="Điều hướng giáo viên">
          <button
            type="button"
            className={teacherView === 'submissions' ? 'nav-link active' : 'nav-link'}
            onClick={() => onTeacherView?.('submissions')}
          >
            Bài nộp
          </button>
          <button
            type="button"
            className={teacherView === 'sources' ? 'nav-link active' : 'nav-link'}
            onClick={() => onTeacherView?.('sources')}
          >
            Nguồn nội dung
          </button>
        </nav>
      ) : (
        <nav aria-label="Điều hướng học sinh">
          <span className="nav-current">Khóa học</span>
          <span>Tiến độ của em</span>
        </nav>
      )}
      <div className="header-user">
        <span className="user-name">{user.full_name}</span>
        <button
          type="button"
          className="logout"
          onClick={() => {
            localStorage.removeItem('token');
            window.location.assign('/');
          }}
        >
          Đăng xuất
        </button>
      </div>
    </header>
  );
}

function lessonExamples(lesson: Lesson): LessonExample[] {
  const examples = collection<LessonExample>(lesson.examples);
  if (examples.length) return [...examples].sort((a, b) => (a.order_index ?? 0) - (b.order_index ?? 0));
  if (!lesson.example_code) return [];
  return [{
    id: -1,
    title: 'Ví dụ minh họa',
    example_type: 'INTRODUCTION',
    source_code: lesson.example_code,
    expected_output: lesson.example_output,
  }];
}

function lessonExercises(lesson: Lesson): Exercise[] {
  const exercises = collection<Exercise>(lesson.exercises);
  if (exercises.length) return [...exercises].sort((a, b) => (a.order_index ?? 0) - (b.order_index ?? 0));
  if (!lesson.assignment) return [];
  return [{
    ...lesson.assignment,
    exercise_type: 'HOMEWORK',
    retry_policy: 'SINGLE_SUBMISSION',
    submission: lesson.submission,
  }];
}

const exampleTypeNames: Record<string, string> = {
  INTRODUCTION: 'Nhập môn',
  INPUT_OUTPUT: 'Input & output',
  REAL_LIFE: 'Gần gũi',
  REVIEW: 'Kết hợp kiến thức',
  DEBUGGING: 'Sửa lỗi',
  CHALLENGE: 'Thử thách',
};

const exerciseTypeNames: Record<string, string> = {
  BASIC: 'Cơ bản',
  APPLICATION: 'Vận dụng',
  DEBUGGING: 'Tìm và sửa lỗi',
  CHALLENGE: 'Thử thách',
  HOMEWORK: 'Bài tập về nhà',
};

function LearningText({value}: {value: unknown}) {
  const text = displayText(value);
  const sections = text.split(/```(?:python|text)?\s*/i);
  return (
    <div className="learning-text">
      {sections.map((section, index) =>
        index % 2 === 1
          ? <pre key={index}><code>{section.trim()}</code></pre>
          : <p key={index}>{section.trim()}</p>,
      )}
    </div>
  );
}

function GoalList({value}: {value: unknown}) {
  const items = listValues(value);
  if (!items.length) return <p className="muted">Nội dung đang được cập nhật.</p>;
  return (
    <ul className="check-list">
      {items.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}
    </ul>
  );
}

function ExampleCard({example, index}: {example: LessonExample; index: number}) {
  const type = example.example_type || 'INTRODUCTION';
  return (
    <details className="example-card" open={index === 0}>
      <summary>
        <span className={`type-badge type-${type.toLowerCase()}`}>{exampleTypeNames[type] || type}</span>
        <span>
          <small>Ví dụ {index + 1}</small>
          <strong>{example.title}</strong>
        </span>
        <span className="details-caret" aria-hidden="true">⌄</span>
      </summary>
      <div className="example-body">
        {(example.objective || example.situation) && (
          <div className="example-context">
            {example.objective && <p><b>Mục tiêu:</b> {example.objective}</p>}
            {example.situation && <p><b>Tình huống:</b> {example.situation}</p>}
          </div>
        )}
        <div className="code-with-output">
          <div>
            <div className="panel-label">Mã Python</div>
            <pre><code>{example.source_code}</code></pre>
          </div>
          <div>
            {example.sample_input !== undefined && displayText(example.sample_input, '') && (
              <>
                <div className="panel-label">Input mẫu</div>
                <pre className="input-output"><code>{displayText(example.sample_input, '')}</code></pre>
              </>
            )}
            <div className="panel-label">Kết quả</div>
            <pre className="output"><code>{displayText(example.expected_output, 'Không có output')}</code></pre>
          </div>
        </div>
        {Boolean(example.explanation) && (
          <div className="explanation">
            <h4>Giải thích từng bước</h4>
            <LearningText value={example.explanation} />
          </div>
        )}
        <div className="example-footer">
          {listValues(example.concepts).length > 0 && (
            <div className="concepts" aria-label="Kiến thức sử dụng">
              {listValues(example.concepts).map(concept => <span key={concept}>{concept}</span>)}
            </div>
          )}
          {example.extension_question && (
            <p className="extension-question"><b>Thử nghĩ thêm:</b> {example.extension_question}</p>
          )}
        </div>
      </div>
    </details>
  );
}

function exerciseSubmission(exercise: Exercise, lesson: Lesson): Submission | null {
  if (exercise.submission) return exercise.submission;
  if (!lesson.submission) return null;
  if (
    lesson.submission.exercise_id === exercise.id
    || lesson.submission.assignment_id === exercise.id
    || exercise.exercise_type === 'HOMEWORK'
  ) return lesson.submission;
  return null;
}

function initialExerciseCode(exercise: Exercise, lesson: Lesson): string {
  return exerciseSubmission(exercise, lesson)?.source_code || exercise.starter_code || '# Viết chương trình của em ở đây\n';
}

function firstSampleInput(exercise: Exercise): string {
  const values = listValues(exercise.sample_inputs);
  return values[0] || '';
}

function runOutput(result: ApiRecord): string {
  const value = result.output ?? result.stdout ?? result.result ?? result.actual_output;
  return displayText(value, 'Chương trình không tạo output.');
}

function ExerciseWorkspace({
  lesson,
  exercises,
  onReload,
}: {
  lesson: Lesson;
  exercises: Exercise[];
  onReload: () => Promise<void>;
}) {
  const [activeId, setActiveId] = useState<number | null>(exercises[0]?.id ?? null);
  const [codes, setCodes] = useState<Record<number, string>>({});
  const [inputs, setInputs] = useState<Record<number, string>>({});
  const [results, setResults] = useState<Record<number, ApiRecord>>({});
  const [attempts, setAttempts] = useState<Record<number, number>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [message, setMessage] = useState<{tone: 'success' | 'error'; text: string} | null>(null);

  useEffect(() => {
    setActiveId(exercises[0]?.id ?? null);
    setCodes(Object.fromEntries(exercises.map(exercise => [exercise.id, initialExerciseCode(exercise, lesson)])));
    setInputs(Object.fromEntries(exercises.map(exercise => [exercise.id, firstSampleInput(exercise)])));
    setResults({});
    setAttempts({});
    setMessage(null);
  }, [lesson.id, exercises.length]);

  const active = exercises.find(exercise => exercise.id === activeId) || exercises[0];
  if (!active) {
    return <Notice tone="error">Bài học chưa có bộ bài tập. Giáo viên cần bổ sung nội dung trước khi xuất bản.</Notice>;
  }

  const homework = active.exercise_type === 'HOMEWORK' || active.retry_policy === 'SINGLE_SUBMISSION';
  const submission = exerciseSubmission(active, lesson);
  const code = codes[active.id] ?? initialExerciseCode(active, lesson);
  const sampleInputs = listValues(active.sample_inputs);
  const sampleOutputs = listValues(active.sample_outputs);

  const runPractice = async () => {
    setBusyId(active.id);
    setMessage(null);
    try {
      const result = await call<ApiRecord>(`/student/exercises/${active.id}/run`, 'POST', {
        source_code: code,
        sample_input: inputs[active.id] || '',
      });
      setResults(current => ({...current, [active.id]: result}));
      setAttempts(current => ({
        ...current,
        [active.id]: Number(result.attempt_number ?? (current[active.id] || 0) + 1),
      }));
    } catch (caught) {
      setResults(current => ({...current, [active.id]: {error: (caught as Error).message}}));
    } finally {
      setBusyId(null);
    }
  };

  const submitHomework = async () => {
    if (!window.confirm('Bài tập về nhà chỉ được nộp một lần. Em đã kiểm tra kỹ mã nguồn và muốn nộp bài?')) return;
    setBusyId(active.id);
    setMessage(null);
    try {
      await call(`/student/exercises/${active.id}/submit`, 'POST', {source_code: code});
      setMessage({tone: 'success', text: 'Đã nộp bài tập về nhà thành công.'});
      await onReload();
    } catch (caught) {
      setMessage({tone: 'error', text: (caught as Error).message});
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="exercise-layout">
      <aside className="exercise-list" aria-label="Danh sách bài tập">
        <div className="exercise-counts">
          <span><b>{exercises.filter(item => item.exercise_type !== 'HOMEWORK').length}</b> luyện tập</span>
          <span><b>{exercises.filter(item => item.exercise_type === 'HOMEWORK').length}</b> về nhà</span>
        </div>
        {exercises.map((exercise, index) => {
          const isHomework = exercise.exercise_type === 'HOMEWORK';
          const submitted = Boolean(exerciseSubmission(exercise, lesson));
          return (
            <button
              type="button"
              key={exercise.id}
              className={exercise.id === active.id ? 'exercise-nav active' : 'exercise-nav'}
              onClick={() => {
                setActiveId(exercise.id);
                setMessage(null);
              }}
            >
              <span className={`exercise-index ${isHomework ? 'homework' : ''}`}>
                {submitted ? '✓' : index + 1}
              </span>
              <span>
                <small>{exerciseTypeNames[exercise.exercise_type] || exercise.exercise_type}</small>
                <strong>{exercise.title}</strong>
              </span>
            </button>
          );
        })}
      </aside>

      <article className="exercise-workbench">
        <div className="workbench-heading">
          <div>
            <span className={`type-badge type-${active.exercise_type.toLowerCase()}`}>
              {exerciseTypeNames[active.exercise_type] || active.exercise_type}
            </span>
            <h3>{active.title}</h3>
          </div>
          <span className="difficulty">{active.difficulty || (homework ? 'Được chấm điểm' : 'Làm lại không giới hạn')}</span>
        </div>
        <LearningText value={active.description} />

        <div className="requirements-grid">
          {Boolean(active.input_description) && <div><b>Input</b><p>{displayText(active.input_description)}</p></div>}
          {Boolean(active.output_description) && <div><b>Output</b><p>{displayText(active.output_description)}</p></div>}
          {Boolean(active.constraints) && <div><b>Ràng buộc</b><p>{displayText(active.constraints)}</p></div>}
        </div>

        {(sampleInputs.length > 0 || sampleOutputs.length > 0) && (
          <div className="sample-cases">
            <h4>Ví dụ minh họa</h4>
            {Array.from({length: Math.max(sampleInputs.length, sampleOutputs.length)}).map((_, index) => (
              <div className="sample-row" key={index}>
                <div><span>Input {index + 1}</span><pre>{sampleInputs[index] || '—'}</pre></div>
                <div><span>Output {index + 1}</span><pre className="output">{sampleOutputs[index] || '—'}</pre></div>
              </div>
            ))}
          </div>
        )}

        {listValues(active.hints).length > 0 && (
          <details className="hints">
            <summary>Xem gợi ý khi em cần</summary>
            <ol>{listValues(active.hints).map((hint, index) => <li key={`${hint}-${index}`}>{hint}</li>)}</ol>
          </details>
        )}

        <div className="editor-heading">
          <label htmlFor={`code-${active.id}`}>Mã Python của em</label>
          {!homework && <span>Đã chạy {attempts[active.id] || 0} lần</span>}
        </div>
        <textarea
          id={`code-${active.id}`}
          className="code-editor"
          spellCheck={false}
          value={code}
          disabled={Boolean(submission)}
          onChange={event => setCodes(current => ({...current, [active.id]: event.target.value}))}
        />

        {!homework && (
          <label className="stdin-field">
            Input để chạy thử
            <textarea
              value={inputs[active.id] || ''}
              onChange={event => setInputs(current => ({...current, [active.id]: event.target.value}))}
              placeholder="Mỗi giá trị nhập trên một dòng"
            />
          </label>
        )}

        {submission ? (
          <div className="submission-result">
            <div className="success-icon" aria-hidden="true">✓</div>
            <div>
              <b>Đã nộp lúc {formatDate(submission.submitted_at, true)}</b>
              {submission.score !== null && submission.score !== undefined
                ? <p>Điểm: <strong>{submission.score}/{active.max_score ?? 10}</strong> · {submission.teacher_comment || 'Chưa có nhận xét.'}</p>
                : <p>Giáo viên đang chấm bài của em.</p>}
            </div>
          </div>
        ) : (
          <div className="editor-actions">
            {homework ? (
              <>
                <p><b>Lưu ý:</b> Đây là bài được chấm điểm và chỉ nộp được một lần.</p>
                <button type="button" className="button-warning" disabled={busyId === active.id} onClick={submitHomework}>
                  {busyId === active.id ? 'Đang nộp...' : 'Nộp bài tập về nhà'}
                </button>
              </>
            ) : (
              <>
                <p>Em có thể sửa mã và chạy thử bao nhiêu lần tùy thích.</p>
                <button type="button" disabled={busyId === active.id} onClick={runPractice}>
                  {busyId === active.id ? 'Đang chạy...' : '▶ Chạy thử'}
                </button>
              </>
            )}
          </div>
        )}

        {message && <Notice tone={message.tone}>{message.text}</Notice>}
        {!homework && results[active.id] && (
          <div className={results[active.id].error ? 'run-result run-error' : 'run-result'}>
            <div className="run-result-heading">
              <b>{results[active.id].error ? 'Không thể chạy chương trình' : 'Kết quả chạy'}</b>
              {results[active.id].execution_time_ms !== undefined && (
                <span>{String(results[active.id].execution_time_ms)} ms</span>
              )}
            </div>
            <pre>{displayText(results[active.id].error, '') || runOutput(results[active.id])}</pre>
            {results[active.id].passed !== undefined && (
              <p className={results[active.id].passed ? 'passed' : 'not-passed'}>
                {results[active.id].passed ? '✓ Kết quả phù hợp.' : 'Kết quả chưa đúng, em hãy thử lại nhé.'}
              </p>
            )}
          </div>
        )}
      </article>
    </div>
  );
}

function SourcesSection({sources}: {sources: LessonSource[]}) {
  return (
    <section className="lesson-section sources-section" id="sources">
      <div className="section-heading">
        <div>
          <p className="eyebrow">ĐÃ ĐỐI CHIẾU</p>
          <h2>Nguồn tham khảo</h2>
        </div>
        <span>{sources.length} nguồn</span>
      </div>
      {sources.length ? (
        <ol className="source-list">
          {sources.map(source => (
            <li key={source.id}>
              <SafeSourceLink source={source} />
              <p>
                {source.publisher || source.author || 'Chưa rõ đơn vị phát hành'}
                {source.python_version ? ` · Python ${source.python_version}` : ''}
              </p>
              <small>
                Truy cập ngày {formatDate(source.accessed_at)}
                {source.license ? ` · Giấy phép: ${source.license}` : ''}
              </small>
            </li>
          ))}
        </ol>
      ) : (
        <Notice tone="error">Bài học chưa có nguồn tham khảo được công bố.</Notice>
      )}
      <p className="external-note">
        Nguồn bên ngoài có thể thay đổi theo thời gian. Toàn bộ kiến thức cần thiết để hoàn thành bài đã có trên trang này.
      </p>
    </section>
  );
}

function LessonPage({
  lesson,
  onBack,
  onReload,
}: {
  lesson: Lesson;
  onBack: () => void;
  onReload: () => Promise<void>;
}) {
  const examples = lessonExamples(lesson);
  const exercises = lessonExercises(lesson);
  const sources = collection<LessonSource>(lesson.sources).filter(source => source.is_active !== false);
  const duration = lesson.estimated_duration
    || (lesson.duration_minutes ? `${lesson.duration_minutes} phút` : '60–90 phút');
  const recap = lesson.lesson_summary ?? lesson.recap ?? lesson.summary;

  return (
    <>
      <div className="lesson-topbar">
        <button type="button" className="link back-link" onClick={onBack}>← Danh sách bài học</button>
        <nav aria-label="Mục lục bài học">
          <a href="#theory">Lý thuyết</a>
          <a href="#examples">Ví dụ</a>
          <a href="#exercises">Bài tập</a>
          <a href="#sources">Nguồn</a>
        </nav>
      </div>
      <main className="lesson">
        <section className="lesson-intro">
          <div>
            <p className="eyebrow">LEVEL {lesson.level_number || '—'} · BÀI {lesson.lesson_number}</p>
            <h1>{lesson.title}</h1>
            <p className="lesson-lead">{lesson.description || lesson.summary}</p>
          </div>
          <div className="metadata-grid" aria-label="Thông tin bài học">
            <div><span>Python</span><b>{lesson.python_version || '3.12+'}</b></div>
            <div><span>Thời lượng</span><b>{duration}</b></div>
            <div><span>Độ khó</span><b>{lesson.difficulty || 'Cơ bản'}</b></div>
            <div><span>Cập nhật</span><b>{formatDate(lesson.updated_at)}</b></div>
            <div><span>Duyệt nội dung</span><b>{(lesson.content_status || lesson.approval_status) === 'PUBLISHED' ? 'Đã duyệt' : lesson.content_status || lesson.approval_status || 'Đã xuất bản'}</b></div>
          </div>
        </section>

        <section className="lesson-section lesson-overview">
          <div>
            <p className="eyebrow">SAU BÀI NÀY</p>
            <h2>Mục tiêu của em</h2>
            <GoalList value={lesson.objectives} />
          </div>
          <aside>
            <span className="aside-icon" aria-hidden="true">🧩</span>
            <h3>Em cần biết trước</h3>
            <GoalList value={lesson.prerequisites} />
          </aside>
        </section>

        <section className="lesson-section theory-section" id="theory">
          <div className="section-heading">
            <div>
              <p className="eyebrow">ĐỌC VÀ THỬ NGHIỆM</p>
              <h2>Lý thuyết</h2>
            </div>
          </div>
          <LearningText value={lesson.theory_content} />
          {Boolean(lesson.remember_notes) && (
            <div className="remember-box">
              <span aria-hidden="true">💡</span>
              <div><b>Em cần nhớ</b><LearningText value={lesson.remember_notes} /></div>
            </div>
          )}
          {Boolean(lesson.common_mistakes) && (
            <div className="mistake-box">
              <span aria-hidden="true">⚠️</span>
              <div><b>Dễ nhầm</b><LearningText value={lesson.common_mistakes} /></div>
            </div>
          )}
        </section>

        <section className="lesson-section examples-section" id="examples">
          <div className="section-heading">
            <div>
              <p className="eyebrow">HỌC QUA TÌNH HUỐNG</p>
              <h2>{examples.length} ví dụ minh họa</h2>
            </div>
            <span>Mở từng ví dụ để khám phá</span>
          </div>
          <div className="examples-list">
            {examples.map((example, index) => <ExampleCard key={example.id} example={example} index={index} />)}
          </div>
        </section>

        <section className="lesson-section exercises-section" id="exercises">
          <div className="section-heading">
            <div>
              <p className="eyebrow">ĐẾN LƯỢT EM</p>
              <h2>{exercises.length} bài tập thực hành</h2>
            </div>
            <span>7 bài luyện tập · 1 bài về nhà</span>
          </div>
          <ExerciseWorkspace lesson={lesson} exercises={exercises} onReload={onReload} />
        </section>

        <section className="lesson-section recap-section">
          <span className="recap-icon" aria-hidden="true">✓</span>
          <div>
            <p className="eyebrow">NHÌN LẠI BÀI HỌC</p>
            <h2>Tóm tắt</h2>
            <LearningText value={recap} />
          </div>
        </section>

        <SourcesSection sources={sources} />
      </main>
    </>
  );
}

function Student({user}: {user: User}) {
  const [dashboard, setDashboard] = useState<ApiRecord>();
  const [levels, setLevels] = useState<Level[]>([]);
  const [selected, setSelected] = useState<{level: Level; lessons: LessonListItem[]}>();
  const [lesson, setLesson] = useState<Lesson>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const refreshDashboard = async () => {
    const data = await call<ApiRecord>('/student/dashboard');
    setDashboard(data);
  };

  useEffect(() => {
    Promise.all([call<ApiRecord>('/student/dashboard'), call<Level[]>('/levels')])
      .then(([dashboardData, levelData]) => {
        setDashboard(dashboardData);
        setLevels(collection<Level>(levelData));
      })
      .catch(caught => setError((caught as Error).message))
      .finally(() => setLoading(false));
  }, []);

  const chooseLevel = async (level: Level) => {
    setLoading(true);
    setError('');
    try {
      const lessons = await call<LessonListItem[]>(`/levels/${level.id}/lessons`);
      setSelected({level, lessons: collection<LessonListItem>(lessons)});
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const openLesson = async (id: number) => {
    setLoading(true);
    setError('');
    try {
      setLesson(await call<Lesson>(`/lessons/${id}`));
      window.scrollTo({top: 0, behavior: 'smooth'});
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const reloadLesson = async () => {
    if (!lesson) return;
    const updated = await call<Lesson>(`/lessons/${lesson.id}`);
    setLesson(updated);
    await refreshDashboard();
    if (selected) {
      const lessons = await call<LessonListItem[]>(`/levels/${selected.level.id}/lessons`);
      setSelected({...selected, lessons: collection<LessonListItem>(lessons)});
    }
  };

  if (lesson) {
    return (
      <>
        <Header user={user} />
        <LessonPage lesson={lesson} onBack={() => setLesson(undefined)} onReload={reloadLesson} />
      </>
    );
  }

  return (
    <main>
      <Header user={user} />
      <section className="hero">
        <p className="eyebrow">XIN CHÀO, {user.full_name.toUpperCase()}</p>
        <h1>{selected ? selected.level.title : 'Hôm nay mình học gì nhỉ?'}</h1>
        {dashboard && !selected && (
          <div className="stats">
            <div><b>{String(dashboard.completed ?? 0)}/{String(dashboard.total_lessons ?? 50)}</b><span>Bài đã hoàn thành</span></div>
            <div><b>{String(dashboard.progress_percent ?? 0)}%</b><span>Tiến độ khóa học</span></div>
            <div><b>{String(dashboard.average_score ?? '—')}</b><span>Điểm trung bình</span></div>
          </div>
        )}
      </section>
      <section className="container">
        {error && <Notice tone="error">{error}</Notice>}
        {loading ? <Spinner /> : selected ? (
          <>
            <button type="button" className="link back-link" onClick={() => setSelected(undefined)}>← Tất cả level</button>
            <div className="page-heading">
              <div><p className="eyebrow">LỘ TRÌNH LEVEL {selected.level.level_number}</p><h2>10 bài học</h2></div>
              <p>{selected.level.description}</p>
            </div>
            <div className="lesson-list">
              {selected.lessons.map(item => (
                <button
                  type="button"
                  className={item.is_completed ? 'lesson-item done' : 'lesson-item'}
                  key={item.id}
                  disabled={!item.is_unlocked}
                  onClick={() => openLesson(item.id)}
                >
                  <span className="lesson-number">{item.is_completed ? '✓' : item.lesson_number}</span>
                  <span className="lesson-item-copy">
                    <b>Bài {item.lesson_number}: {item.title}</b>
                    {item.summary && <small>{item.summary}</small>}
                    <em>{item.is_completed ? 'Đã hoàn thành' : item.is_unlocked ? 'Sẵn sàng học' : 'Hoàn thành bài trước để mở khóa'}</em>
                  </span>
                  <span className="lesson-arrow" aria-hidden="true">{item.is_unlocked ? '→' : '🔒'}</span>
                </button>
              ))}
            </div>
          </>
        ) : (
          <>
            <div className="page-heading">
              <div><p className="eyebrow">LỘ TRÌNH HỌC</p><h2>5 chặng đường Python</h2></div>
              <p>50 bài học được sắp xếp từ nền tảng đến dự án cuối khóa.</p>
            </div>
            <div className="cards">
              {levels.map(level => (
                <article className="card" key={level.id}>
                  <span>LEVEL {level.level_number} · {level.lesson_count} BÀI</span>
                  <h3>{level.title.replace(/^Level \d+:\s*/, '')}</h3>
                  <p>{level.description}</p>
                  <button type="button" onClick={() => chooseLevel(level)}>Xem 10 bài <span aria-hidden="true">→</span></button>
                </article>
              ))}
            </div>
          </>
        )}
      </section>
    </main>
  );
}

function Grade({submission, done}: {submission: ApiRecord; done: () => void}) {
  const maxScore = Number(submission.max_score ?? 10);
  const [score, setScore] = useState(Number(submission.score ?? 8));
  const [comment, setComment] = useState(String(submission.teacher_comment ?? ''));
  const [lock, setLock] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  return (
    <section className="grade">
      <h2>Điểm và nhận xét</h2>
      <label>
        Điểm / {maxScore}
        <input type="number" min="0" max={maxScore} step="0.25" value={score} onChange={event => setScore(+event.target.value)} />
      </label>
      <label>
        Nhận xét
        <textarea value={comment} maxLength={3000} onChange={event => setComment(event.target.value)} />
      </label>
      <label className="checkbox-label">
        <input type="checkbox" checked={lock} onChange={event => setLock(event.target.checked)} />
        Khóa kết quả sau khi lưu
      </label>
      {error && <Notice tone="error">{error}</Notice>}
      <button
        type="button"
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          setError('');
          try {
            await call(`/teacher/submissions/${String(submission.id)}/grade`, 'PATCH', {
              score,
              teacher_comment: comment,
              lock_grade: lock,
            });
            done();
          } catch (caught) {
            setError((caught as Error).message);
          } finally {
            setBusy(false);
          }
        }}
      >
        {busy ? 'Đang lưu...' : 'Lưu kết quả'}
      </button>
    </section>
  );
}

const sourceTypeNames: Record<string, string> = {
  OFFICIAL_DOCUMENTATION: 'Tài liệu chính thức',
  EDUCATIONAL_PROJECT: 'Dự án giáo dục',
  STYLE_GUIDE: 'Hướng dẫn phong cách',
  REFERENCE: 'Tài liệu tham khảo',
  OTHER: 'Nguồn khác',
};

function ContentSources() {
  const [sources, setSources] = useState<LessonSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [query, setQuery] = useState('');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [draft, setDraft] = useState<Partial<LessonSource>>({});
  const [saving, setSaving] = useState(false);
  const [checkingId, setCheckingId] = useState<number | null>(null);
  const [newSource, setNewSource] = useState<Partial<LessonSource>>({
    lesson_id: undefined,
    title: '',
    publisher: '',
    url: '',
    source_type: 'REFERENCE',
    python_version: '3.12+',
  });

  const loadSources = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await call<unknown>('/teacher/content-sources');
      setSources(collection<LessonSource>(data));
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSources();
  }, []);

  const filtered = useMemo(() => {
    const keyword = query.trim().toLocaleLowerCase('vi');
    if (!keyword) return sources;
    return sources.filter(source =>
      [source.title, source.publisher, source.lesson_title, source.source_type]
        .some(value => String(value || '').toLocaleLowerCase('vi').includes(keyword)),
    );
  }, [query, sources]);

  const updateSource = async (sourceId: number, patch: Partial<LessonSource>) => {
    setSaving(true);
    setError('');
    setNotice('');
    try {
      const updated = await call<LessonSource>(`/teacher/sources/${sourceId}`, 'PATCH', patch);
      setSources(current => current.map(source => source.id === sourceId ? {...source, ...patch, ...updated} : source));
      setEditingId(null);
      setNotice('Đã cập nhật nguồn tham khảo.');
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const checkSource = async (sourceId: number) => {
    setCheckingId(sourceId);
    setError('');
    setNotice('');
    try {
      const result = await call<LessonSource & {status?: string}>(`/teacher/sources/${sourceId}/check`, 'POST');
      setSources(current => current.map(source => source.id === sourceId
        ? {...source, check_status: result.status || result.check_status, last_checked_at: result.last_checked_at}
        : source));
      setNotice('Đã kiểm tra liên kết nguồn.');
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setCheckingId(null);
    }
  };

  const createSource = async () => {
    if (!newSource.lesson_id) {
      setError('Hãy nhập ID bài học.');
      return;
    }
    setSaving(true);
    setError('');
    setNotice('');
    try {
      const created = await call<LessonSource>(
        `/teacher/lessons/${newSource.lesson_id}/sources`,
        'POST',
        {
          title: newSource.title,
          publisher: newSource.publisher,
          author: newSource.author || null,
          url: newSource.url,
          source_type: newSource.source_type || 'REFERENCE',
          python_version: newSource.python_version || '3.12+',
          license: newSource.license || null,
          is_primary_source: Boolean(newSource.is_primary_source),
          domain_approved: false,
        },
      );
      setSources(current => [...current, created]);
      setNewSource({title: '', publisher: '', url: '', source_type: 'REFERENCE', python_version: '3.12+'});
      setNotice('Đã thêm nguồn tham khảo.');
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const inactive = sources.filter(source => source.is_active === false).length;
  const official = sources.filter(source => source.is_primary_source).length;
  const needsAttention = sources.filter(source =>
    source.is_reachable === false || ['BROKEN', 'INVALID', 'INACTIVE', 'UNREACHABLE', 'HTTP_ERROR'].includes(source.check_status || source.status || ''),
  ).length;

  return (
    <>
      <section className="hero teacher-hero">
        <p className="eyebrow">QUẢN TRỊ NỘI DUNG</p>
        <h1>Nguồn tham khảo bài học</h1>
        <p>Theo dõi nguồn chính thức, ngày kiểm tra và trạng thái liên kết của toàn bộ khóa học.</p>
        <div className="stats">
          <div><b>{sources.length}</b><span>Tổng số nguồn</span></div>
          <div><b>{official}</b><span>Nguồn chính thức</span></div>
          <div><b>{inactive}</b><span>Đang vô hiệu hóa</span></div>
          <div><b>{needsAttention}</b><span>Cần kiểm tra</span></div>
        </div>
      </section>
      <section className="container">
        <div className="table-toolbar">
          <div>
            <p className="eyebrow">50 BÀI HỌC</p>
            <h2>Bảng quản lý nguồn</h2>
          </div>
          <label className="search-field">
            <span className="sr-only">Tìm nguồn tham khảo</span>
            <input
              type="search"
              value={query}
              onChange={event => setQuery(event.target.value)}
              placeholder="Tìm bài học, nguồn, đơn vị..."
            />
          </label>
        </div>
        {error && <Notice tone="error">{error}</Notice>}
        {notice && <Notice tone="success">{notice}</Notice>}
        <details className="hints source-create">
          <summary>+ Thêm nguồn tham khảo</summary>
          <form
            className="source-edit-form"
            onSubmit={event => {
              event.preventDefault();
              createSource();
            }}
          >
            <label>ID bài học<input type="number" min="1" value={newSource.lesson_id || ''} onChange={event => setNewSource({...newSource, lesson_id: Number(event.target.value)})} required /></label>
            <label>Tên nguồn<input value={newSource.title || ''} onChange={event => setNewSource({...newSource, title: event.target.value})} required /></label>
            <label>Đơn vị phát hành<input value={newSource.publisher || ''} onChange={event => setNewSource({...newSource, publisher: event.target.value})} required /></label>
            <label className="field-wide">URL HTTPS<input type="url" pattern="https://.*" value={newSource.url || ''} onChange={event => setNewSource({...newSource, url: event.target.value})} required /></label>
            <label>
              Loại nguồn
              <select value={newSource.source_type || 'REFERENCE'} onChange={event => setNewSource({...newSource, source_type: event.target.value})}>
                {Object.entries(sourceTypeNames).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <label>Phiên bản Python<input value={newSource.python_version || '3.12+'} onChange={event => setNewSource({...newSource, python_version: event.target.value})} /></label>
            <button type="submit" disabled={saving}>{saving ? 'Đang thêm...' : 'Thêm nguồn'}</button>
          </form>
        </details>
        {loading ? <Spinner label="Đang tải các nguồn tham khảo..." /> : (
          <div className="table-wrap">
            <table className="sources-table">
              <thead>
                <tr>
                  <th>Bài học</th>
                  <th>Nguồn</th>
                  <th>Loại</th>
                  <th>Chính thức</th>
                  <th>Lần kiểm tra cuối</th>
                  <th>Trạng thái</th>
                  <th><span className="sr-only">Thao tác</span></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(source => (
                  <React.Fragment key={source.id}>
                    <tr className={source.is_active === false ? 'row-inactive' : ''}>
                      <td data-label="Bài học">
                        <b>{source.lesson_title || `Bài học #${source.lesson_id ?? '—'}`}</b>
                        {(source.level_number || source.lesson_number) && (
                          <small>Level {source.level_number ?? '—'} · Bài {source.lesson_number ?? '—'}</small>
                        )}
                      </td>
                      <td data-label="Nguồn">
                        <SafeSourceLink source={source} />
                        <small>{source.publisher || source.author || 'Chưa cập nhật đơn vị'}</small>
                      </td>
                      <td data-label="Loại"><span className="source-type">{sourceTypeNames[source.source_type || ''] || source.source_type || 'Khác'}</span></td>
                      <td data-label="Chính thức">
                        <span className={source.is_primary_source ? 'status-pill status-good' : 'status-pill'}>
                          {source.is_primary_source ? 'Có' : 'Không'}
                        </span>
                      </td>
                      <td data-label="Lần kiểm tra cuối">{formatDate(source.last_checked_at)}</td>
                      <td data-label="Trạng thái">
                        <span className={source.is_active === false ? 'status-pill status-off' : 'status-pill status-good'}>
                          {source.is_active === false ? 'Đã tắt' : ['UNREACHABLE', 'HTTP_ERROR', 'BROKEN'].includes(source.check_status || source.status || '') ? 'Link lỗi' : 'Đang dùng'}
                        </span>
                      </td>
                      <td className="row-actions">
                        <button
                          type="button"
                          className="button-small button-secondary"
                          disabled={checkingId === source.id}
                          onClick={() => checkSource(source.id)}
                        >
                          {checkingId === source.id ? 'Đang kiểm tra...' : 'Kiểm tra URL'}
                        </button>
                        <button
                          type="button"
                          className="button-small button-secondary"
                          onClick={() => {
                            setEditingId(editingId === source.id ? null : source.id);
                            setDraft(source);
                            setNotice('');
                          }}
                        >
                          {editingId === source.id ? 'Đóng' : 'Chỉnh sửa'}
                        </button>
                      </td>
                    </tr>
                    {editingId === source.id && (
                      <tr className="edit-row">
                        <td colSpan={7}>
                          <form
                            className="source-edit-form"
                            onSubmit={event => {
                              event.preventDefault();
                              updateSource(source.id, {
                                title: draft.title,
                                publisher: draft.publisher,
                                author: draft.author,
                                url: draft.url,
                                source_type: draft.source_type,
                                python_version: draft.python_version,
                                license: draft.license,
                                accessed_at: draft.accessed_at,
                                is_primary_source: Boolean(draft.is_primary_source),
                                is_active: draft.is_active !== false,
                              });
                            }}
                          >
                            <label>Tên nguồn<input value={draft.title || ''} onChange={event => setDraft({...draft, title: event.target.value})} required /></label>
                            <label>Đơn vị phát hành<input value={draft.publisher || ''} onChange={event => setDraft({...draft, publisher: event.target.value})} /></label>
                            <label>Tác giả<input value={draft.author || ''} onChange={event => setDraft({...draft, author: event.target.value})} /></label>
                            <label className="field-wide">URL HTTPS<input type="url" pattern="https://.*" value={draft.url || ''} onChange={event => setDraft({...draft, url: event.target.value})} required /></label>
                            <label>
                              Loại nguồn
                              <select value={draft.source_type || 'REFERENCE'} onChange={event => setDraft({...draft, source_type: event.target.value})}>
                                {Object.entries(sourceTypeNames).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                              </select>
                            </label>
                            <label>Phiên bản Python<input value={draft.python_version || ''} onChange={event => setDraft({...draft, python_version: event.target.value})} /></label>
                            <label>Giấy phép<input value={draft.license || ''} onChange={event => setDraft({...draft, license: event.target.value})} /></label>
                            <label>Ngày truy cập<input type="date" value={dateInputValue(draft.accessed_at)} onChange={event => setDraft({...draft, accessed_at: event.target.value})} /></label>
                            <div className="source-edit-checks">
                              <label className="checkbox-label">
                                <input type="checkbox" checked={Boolean(draft.is_primary_source)} onChange={event => setDraft({...draft, is_primary_source: event.target.checked})} />
                                Nguồn chính thức
                              </label>
                              <label className="checkbox-label">
                                <input type="checkbox" checked={draft.is_active !== false} onChange={event => setDraft({...draft, is_active: event.target.checked})} />
                                Đang sử dụng
                              </label>
                            </div>
                            <div className="form-actions">
                              <button type="button" className="button-secondary" onClick={() => setEditingId(null)}>Hủy</button>
                              <button type="submit" disabled={saving}>{saving ? 'Đang lưu...' : 'Lưu thay đổi'}</button>
                            </div>
                          </form>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                ))}
                {!filtered.length && (
                  <tr><td colSpan={7} className="empty-cell">Không tìm thấy nguồn phù hợp.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        )}
        <p className="external-note">
          Việc cập nhật metadata nguồn không tự động thay đổi nội dung bài học. Nội dung mới vẫn cần giáo viên xem xét và phê duyệt.
        </p>
      </section>
    </>
  );
}

function Teacher({user}: {user: User}) {
  const pathView = (): 'submissions' | 'sources' =>
    window.location.pathname === '/teacher/content-sources' ? 'sources' : 'submissions';
  const [view, setView] = useState<'submissions' | 'sources'>(pathView);
  const [dashboard, setDashboard] = useState<ApiRecord>();
  const [submissions, setSubmissions] = useState<ApiRecord[]>([]);
  const [selected, setSelected] = useState<ApiRecord>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadSubmissions = async () => {
    setLoading(true);
    setError('');
    try {
      const [dashboardData, submissionData] = await Promise.all([
        call<ApiRecord>('/teacher/dashboard'),
        call<unknown>('/teacher/submissions'),
      ]);
      setDashboard(dashboardData);
      setSubmissions(collection<ApiRecord>(submissionData));
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSubmissions();
  }, []);

  useEffect(() => {
    const listener = () => setView(pathView());
    window.addEventListener('popstate', listener);
    return () => window.removeEventListener('popstate', listener);
  }, []);

  const navigate = (next: 'submissions' | 'sources') => {
    const path = next === 'sources' ? '/teacher/content-sources' : '/teacher';
    window.history.pushState({}, '', path);
    setView(next);
    setSelected(undefined);
    window.scrollTo({top: 0, behavior: 'smooth'});
  };

  if (selected) {
    return (
      <>
        <Header user={user} teacherView={view} onTeacherView={navigate} />
        <main className="teacher grade-page">
          <button type="button" className="link back-link" onClick={() => setSelected(undefined)}>← Danh sách bài nộp</button>
          <p className="eyebrow">CHẤM BÀI</p>
          <h1>{String(selected.student_name || 'Học sinh')}</h1>
          <p className="lesson-lead">{String(selected.lesson_title || selected.exercise_title || 'Bài tập Python')}</p>
          <div className="grading-layout">
            <section>
              <div className="panel-label">Mã nguồn học sinh đã nộp</div>
              <pre className="submitted-code"><code>{String(selected.source_code || '')}</code></pre>
            </section>
            <Grade
              submission={selected}
              done={() => {
                setSelected(undefined);
                loadSubmissions();
              }}
            />
          </div>
        </main>
      </>
    );
  }

  return (
    <main>
      <Header user={user} teacherView={view} onTeacherView={navigate} />
      {view === 'sources' ? <ContentSources /> : (
        <>
          <section className="hero teacher-hero">
            <p className="eyebrow">BẢNG ĐIỀU KHIỂN GIÁO VIÊN</p>
            <h1>Bài nộp của lớp</h1>
            <div className="stats">
              {dashboard && [
                ['Học sinh', dashboard.students],
                ['Bài đã nộp', dashboard.submissions],
                ['Chờ chấm', dashboard.pending],
                ['Điểm TB', dashboard.average_score ?? '—'],
              ].map(([label, value]) => <div key={String(label)}><b>{String(value ?? 0)}</b><span>{String(label)}</span></div>)}
            </div>
          </section>
          <section className="container">
            <div className="page-heading">
              <div><p className="eyebrow">HOẠT ĐỘNG GẦN ĐÂY</p><h2>Bài nộp cần chấm</h2></div>
              <p>Bài tập về nhà là bài duy nhất được học sinh nộp chính thức.</p>
            </div>
            {error && <Notice tone="error">{error}</Notice>}
            {loading ? <Spinner /> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Học sinh</th><th>Bài học</th><th>Thời gian</th><th>Trạng thái</th><th><span className="sr-only">Thao tác</span></th></tr></thead>
                  <tbody>
                    {submissions.map(submission => (
                      <tr key={String(submission.id)}>
                        <td data-label="Học sinh"><b>{String(submission.student_name || '—')}</b></td>
                        <td data-label="Bài học">{String(submission.lesson_title || submission.exercise_title || '—')}</td>
                        <td data-label="Thời gian">{formatDate(String(submission.submitted_at || ''), true)}</td>
                        <td data-label="Trạng thái">
                          <span className={submission.status === 'GRADED' ? 'status-pill status-good' : 'status-pill status-pending'}>
                            {submission.status === 'GRADED' ? 'Đã chấm' : 'Chờ chấm'}
                          </span>
                        </td>
                        <td className="row-actions"><button type="button" className="button-small" onClick={() => setSelected(submission)}>Xem / chấm</button></td>
                      </tr>
                    ))}
                    {!submissions.length && <tr><td colSpan={5} className="empty-cell">Chưa có bài tập về nhà nào được nộp.</td></tr>}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(Boolean(localStorage.getItem('token')));
  const publicPage = window.location.pathname.replace(/\/+$/, '') || '/';

  useEffect(() => {
    if (publicPage === '/privacy' || publicPage === '/terms') {
      setChecking(false);
      return;
    }
    if (!localStorage.getItem('token')) {
      setChecking(false);
      return;
    }
    call<User>('/auth/me')
      .then(setUser)
      .catch(() => localStorage.removeItem('token'))
      .finally(() => setChecking(false));
  }, [publicPage]);

  if (publicPage === '/privacy' || publicPage === '/terms') {
    return (
      <>
        <LegalPage page={publicPage === '/privacy' ? 'privacy' : 'terms'} />
        <SiteFooter />
      </>
    );
  }

  return (
    <>
      {checking
        ? <main className="app-loading"><Spinner label="Đang mở lớp học..." /></main>
        : user
          ? user.role === 'TEACHER' ? <Teacher user={user} /> : <Student user={user} />
          : <Login onLogin={setUser} />}
      <SiteFooter />
    </>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
