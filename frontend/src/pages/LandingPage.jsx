import {
  ArrowRight,
  BookOpen,
  ChevronDown,
  Cpu,
  FileAudio,
  Globe2,
  Headphones,
  Link2,
  ListVideo,
  Mic,
  Moon,
  RefreshCw,
  ScanSearch,
  Server,
  ShieldCheck,
  Sparkles,
  Sun,
  Youtube,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import { ROUTES } from '../constants';
import { useThemeStore } from '../stores/themeStore';

const PROVIDERS = [
  {
    name: 'Google Gemini',
    detail: 'Default · Files API per chunk · free-tier friendly',
    icon: Sparkles,
  },
  {
    name: 'NVIDIA NIM',
    detail: 'Inline audio_url · strong multimodal models',
    icon: Cpu,
  },
  {
    name: 'OpenAI / OpenRouter',
    detail: 'Any OpenAI-compatible endpoint + model',
    icon: Globe2,
  },
  {
    name: 'Offline mock',
    detail: 'No key needed — pipeline smoke testing',
    icon: Server,
  },
];

const FEATURES = [
  {
    icon: FileAudio,
    title: 'Hear the whole video',
    body: 'Lossless audio extraction, 1-hour chunks with overlap, and a map–reduce pass that turns the whole file into topics instead of one guess.',
    wide: true,
  },
  {
    icon: ScanSearch,
    title: 'A timeline you can trust',
    body: 'Normalized timestamps and fuzzy overlap deduplication keep the narrative coherent across chunks.',
  },
  {
    icon: ListVideo,
    title: 'SEO built for YouTube',
    body: 'A click-worthy title, a description with chapters, tags and an SEO score — validated against YouTube limits.',
  },
  {
    icon: RefreshCw,
    title: 'It fixes its own output',
    body: 'If validation fails, the model gets the exact issues and regenerates. Up to two repair attempts before it gives up.',
    accent: true,
  },
  {
    icon: Youtube,
    title: 'Publish in one click',
    body: 'Connect YouTube once, browse your videos, then apply title, description, tags, visibility and an optional thumbnail. Defaults to Private.',
  },
  {
    icon: ShieldCheck,
    title: 'Local-first & provider-agnostic',
    body: 'Binds to 127.0.0.1 by default, no accounts, no analytics. Swap Gemini, NVIDIA, OpenAI-compatible, or the offline mock without changing the app.',
    wide: true,
  },
];

const STEPS = [
  {
    n: '01',
    title: 'Upload your video',
    body: 'Resumable 32 MiB uploads. The file stays in your local storage.',
  },
  {
    n: '02',
    title: 'Extract & chunk locally',
    body: 'FFmpeg pulls the audio losslessly and slices it into overlapping chunks.',
  },
  {
    n: '03',
    title: 'Map, reduce, repair',
    body: 'The AI maps each chunk, the timeline merges the topics, and Reduce writes the SEO object.',
  },
  {
    n: '04',
    title: 'Validate & publish',
    body: 'YouTube constraints are checked; fix-up loops run if needed. Then publish metadata.',
  },
];

const USE_CASES = [
  {
    icon: Mic,
    title: 'Creators',
    body: 'Turn long-form explanations and talks into searchable titles, descriptions and chapters.',
  },
  {
    icon: BookOpen,
    title: 'Educators & lecturers',
    body: 'Derive lesson structure and keyword-rich metadata from hours of recorded content.',
  },
  {
    icon: Headphones,
    title: 'Podcasters',
    body: 'Generate show notes, chapter markers and a description that people actually read.',
  },
];

const FAQ = [
  {
    q: 'Do I need an account?',
    a: 'No. YouTube SEO Studio is local-first: no sign-up, no cloud account, no analytics. Your data stays in local folders and a local PostgreSQL database.',
  },
  {
    q: 'Where is my video processed?',
    a: 'Validation, audio extraction and chunking happen on your machine with FFmpeg. Only the extracted audio chunks are sent to the AI provider you choose — the video file itself is not uploaded to the provider.',
  },
  {
    q: 'Which AI providers work?',
    a: 'Google Gemini (default), NVIDIA NIM, any OpenAI/OpenRouter-compatible endpoint with your own base URL and model, and an offline mock provider for smoke tests.',
  },
  {
    q: 'Can it publish to YouTube directly?',
    a: 'Yes. Connect YouTube once, browse your videos and playlists, then apply the generated title, description, tags, visibility and an optional thumbnail. Publishing defaults to Private so you can review first.',
  },
  {
    q: 'Does it handle long videos?',
    a: 'Yes. Long videos are split into chunks and analyzed with map–reduce, with timeline normalization, deduplication, and repair loops. Uploads are resumable.',
  },
  {
    q: 'Is my data private?',
    a: 'Services bind to 127.0.0.1 by default and there is no telemetry. The only outbound AI traffic is the audio chunk sent to your chosen provider.',
  },
];

function Section({ id, label, title, children, className = '' }) {
  return (
    <section id={id} className={`mx-auto w-full max-w-6xl px-5 py-20 sm:px-8 sm:py-24 ${className}`}>
      <div className="mx-auto max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-[var(--landing-label)]">{label}</p>
        <h2 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">{title}</h2>
      </div>
      <div className="mt-10">{children}</div>
    </section>
  );
}

function Mockup() {
  return (
    <div className="relative mx-auto w-full max-w-4xl">
      <div className="rounded-3xl border border-[var(--landing-border)] bg-[var(--landing-surface)]/90 p-3 shadow-2xl shadow-violet-500/10 backdrop-blur sm:p-4">
        <div className="flex items-center gap-2 border-b border-[var(--landing-border)] px-1 pb-3">
          <span className="h-2.5 w-2.5 rounded-full bg-[#ff5f57]" />
          <span className="h-2.5 w-2.5 rounded-full bg-[#febc2e]" />
          <span className="h-2.5 w-2.5 rounded-full bg-[#28c840]" />
          <span className="ml-2 truncate rounded-md bg-[var(--landing-surface)] px-3 py-1 text-[11px] text-[var(--landing-muted)] font-medium">
            youtube-seo-studio · processing
          </span>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div className="rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-surface)] p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="flex items-center gap-2 text-xs font-semibold text-[var(--landing-text)]">
                <FileAudio className="h-4 w-4 text-violet-400" /> Audio analysis
              </p>
              <span className="rounded-full bg-cyan-400/10 px-2 py-0.5 text-[10px] font-medium text-[var(--landing-label)]">
                chunk 1/1
              </span>
            </div>

            <div className="mt-4 flex h-16 items-center gap-1">
              {Array.from({ length: 42 }).map((_, i) => (
                <span
                  key={i}
                  className="w-1 rounded-full bg-gradient-to-t from-violet-500/70 to-cyan-400/80"
                  style={{ height: `${20 + ((i * 37) % 80)}%` }}
                />
              ))}
            </div>

            <div className="mt-4 space-y-2">
              {[
                '00:00 — Opening prayer & context',
                '02:10 — Core teaching begins',
                '05:40 — Practical application',
                '08:00 — Reflection & close',
              ].map((line) => (
                <div key={line} className="flex items-center gap-2 text-[11px] text-[var(--landing-muted)] font-medium">
                  <span className="rounded bg-[var(--landing-surface)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--landing-label)]">
                    {line.slice(0, 5)}
                  </span>
                  <span className="truncate">{line.slice(6)}</span>
                </div>
              ))}
            </div>

            <div className="mt-4 flex items-center gap-2 text-[11px] text-[var(--landing-muted)] font-medium">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              4 topics normalized · overlap deduplicated
            </div>
          </div>

          <div className="rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-surface)] p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="flex items-center gap-2 text-xs font-semibold text-[var(--landing-text)]">
                <ListVideo className="h-4 w-4 text-cyan-400" /> SEO output
              </p>
              <span className="rounded-full bg-emerald-400/10 px-2 py-0.5 text-[10px] font-medium text-[var(--landing-success)]">
                validated
              </span>
            </div>

            <p className="mt-3 text-sm font-semibold leading-snug text-[var(--landing-text)]">
              Learn the Basics of Dua with Clarity — Step-by-Step Guide
            </p>
            <p className="mt-2 line-clamp-3 text-[11px] leading-relaxed text-[var(--landing-muted)] font-medium">
              A clear walkthrough of the dua, its meaning, and how to apply it in daily life, with
              practical examples and common mistakes to avoid.
            </p>

            <div className="mt-3 flex flex-wrap gap-1.5">
              {['dua', 'islam', 'guidance', 'beginners', 'nasheed'].map((tag) => (
                <span key={tag} className="rounded-md bg-[var(--landing-surface)] px-2 py-1 text-[10px] text-[var(--landing-text)]">
                  {tag}
                </span>
              ))}
            </div>

            <div className="mt-3 space-y-1 text-[11px] text-[var(--landing-muted)] font-medium">
              <div className="flex justify-between gap-2">
                <span>Chapters</span>
                <span className="text-[var(--landing-text)]">4</span>
              </div>
              <div className="flex justify-between gap-2">
                <span>SEO score</span>
                <span className="font-semibold text-[var(--landing-success)]">92/100</span>
              </div>
            </div>

            <div className="mt-3 flex items-center gap-2 border-t border-[var(--landing-border)] pt-3">
              <Link2 className="h-3.5 w-3.5 text-violet-400" />
              <span className="text-[11px] text-[var(--landing-text)]">Ready to publish (Private)</span>
            </div>
          </div>
        </div>
      </div>

      <div className="absolute -left-3 top-10 hidden -rotate-3 rounded-xl border border-[var(--landing-border)] bg-[var(--landing-surface)] px-3 py-2 text-[11px] text-[var(--landing-text)] shadow-lg sm:block">
        <span className="text-violet-400">●</span> map 4 topics
      </div>
      <div className="absolute -right-2 bottom-12 hidden rotate-2 rounded-xl border border-[var(--landing-border)] bg-[var(--landing-surface)] px-3 py-2 text-[11px] text-[var(--landing-text)] shadow-lg sm:block">
        <span className="text-cyan-400">✓</span> validated
      </div>
    </div>
  );
}

export default function LandingPage() {
  const resolved = useThemeStore((state) => state.resolved);
  const setTheme = useThemeStore((state) => state.setTheme);
  const isDark = resolved === 'dark';

  return (
    <div className="relative min-h-screen overflow-hidden bg-[var(--landing-bg)] text-[var(--landing-text)] antialiased">
      <style>{`
        .landing-faq summary { list-style: none; }
        .landing-faq summary::-webkit-details-marker { display: none; }
        .landing-faq[open] .landing-chevron { transform: rotate(180deg); }
      `}</style>

      {/* Background: grid + a single violet/cyan glow family. */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <div
          className="absolute inset-0 opacity-[0.35]"
          style={{
            backgroundImage: `linear-gradient(to right, ${isDark ? 'rgba(255,255,255,0.06)' : 'rgba(9,9,11,0.06)'} 1px, transparent 1px), linear-gradient(to bottom, ${isDark ? 'rgba(255,255,255,0.06)' : 'rgba(9,9,11,0.06)'} 1px, transparent 1px)`,
            backgroundSize: '64px 64px',
            maskImage:
              'radial-gradient(ellipse 80% 60% at 50% 0%, black 40%, transparent 100%)',
            WebkitMaskImage:
              'radial-gradient(ellipse 80% 60% at 50% 0%, black 40%, transparent 100%)',
          }}
        />
        <div className="absolute -top-40 left-1/2 h-[36rem] w-[44rem] -translate-x-1/2 rounded-full bg-violet-600/20 blur-[120px]" />
        <div className="absolute -top-24 left-[18%] h-[24rem] w-[24rem] rounded-full bg-cyan-500/10 blur-[120px]" />
        <div className="absolute inset-0 bg-gradient-to-b from-transparent via-[var(--landing-bg)]/60 to-[var(--landing-bg)]" />
      </div>

      <header className="sticky top-0 z-50 border-b border-[var(--landing-border)] bg-[var(--landing-bg)]/80 backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500 to-cyan-400 text-[#0a0a12]">
              <Youtube className="h-4 w-4" />
            </span>
            <span className="text-sm font-semibold tracking-tight">YouTube SEO Studio</span>
          </Link>
          <nav className="hidden items-center gap-6 text-sm text-[var(--landing-muted)] font-medium md:flex">
            <a href="#features" className="transition-colors hover:text-[var(--landing-text)]">
              Features
            </a>
            <a href="#how" className="transition-colors hover:text-[var(--landing-text)]">
              How it works
            </a>
            <a href="#providers" className="transition-colors hover:text-[var(--landing-text)]">
              Providers
            </a>
            <a href="#faq" className="transition-colors hover:text-[var(--landing-text)]">
              FAQ
            </a>
          </nav>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-[var(--landing-border)] bg-[var(--landing-surface)] text-[var(--landing-muted)] font-medium transition-colors hover:text-[var(--landing-text)]"
              aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
              title={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              to={ROUTES.dashboard}
              className="hidden rounded-full border border-[var(--landing-border)] bg-[var(--landing-surface)] px-4 py-2 text-sm font-medium text-[var(--landing-text)] transition-colors hover:bg-[var(--landing-surface)] sm:inline-flex"
            >
              Open app
            </Link>
            <Link
              to="/new-analysis"
              className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-violet-500 to-cyan-500 px-4 py-2 text-sm font-semibold text-[#0a0a12] transition-shadow hover:shadow-lg hover:shadow-violet-500/25"
            >
              Start free
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="relative">
          <div className="mx-auto w-full max-w-6xl px-5 pb-16 pt-16 sm:px-8 sm:pt-24 lg:pb-24">
            <div className="grid items-center gap-14 lg:grid-cols-[1.05fr_0.95fr]">
              <div>
                <span className="inline-flex items-center gap-2 rounded-full border border-[var(--landing-border)] bg-[var(--landing-surface)] px-3 py-1 text-xs text-[var(--landing-text)]">
                  <Sparkles className="h-3.5 w-3.5 text-violet-400" />
                  Local-first AI YouTube SEO
                </span>
                <h1 className="mt-6 text-4xl font-bold leading-[1.04] tracking-tight sm:text-6xl lg:text-7xl">
                  Turn your video into a{' '}
                  <span className="bg-gradient-to-r from-[var(--landing-gradient-from)] via-[var(--landing-gradient-mid)] to-[var(--landing-gradient-to)] bg-clip-text text-transparent">
                    title
                  </span>{' '}
                  people click.
                </h1>
                <p className="mt-6 max-w-xl text-base leading-relaxed text-[var(--landing-muted)] font-medium sm:text-lg">
                  Upload a long-form video. YouTube SEO Studio extracts the audio, maps the ideas with
                  AI, and returns a validated title, description, tags and chapters — then helps you
                  publish them in one click.
                </p>
                <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                  <Link
                    to="/new-analysis"
                    className="inline-flex items-center justify-center gap-2 rounded-full bg-gradient-to-r from-violet-500 to-cyan-500 px-6 py-3 text-sm font-semibold text-[#0a0a12] transition-shadow hover:shadow-lg hover:shadow-violet-500/30"
                  >
                    Start analyzing
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                  <a
                    href="#how"
                    className="inline-flex items-center justify-center gap-2 rounded-full border border-[var(--landing-border)] bg-[var(--landing-surface)] px-6 py-3 text-sm font-medium text-[var(--landing-text)] transition-colors hover:bg-[var(--landing-surface)]"
                  >
                    See how it works
                  </a>
                </div>
                <p className="mt-4 text-xs text-[var(--landing-muted)] font-medium">
                  No account · runs on your machine · only audio chunks go to your AI provider
                </p>
              </div>

              <Mockup />
            </div>
          </div>
        </section>

        {/* Provider strip */}
        <section className="border-y border-[var(--landing-border)] bg-white/[0.02]">
          <div className="mx-auto w-full max-w-6xl px-5 py-6 sm:px-8">
            <p className="text-center text-[11px] font-semibold uppercase tracking-[0.2em] text-[var(--landing-muted)]">
              Works with the AI provider you choose
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
              {PROVIDERS.map((provider) => (
                <span
                  key={provider.name}
                  className="inline-flex items-center gap-2 rounded-full border border-[var(--landing-border)] bg-[var(--landing-surface)] px-3.5 py-1.5 text-xs text-[var(--landing-text)]"
                >
                  <provider.icon className="h-3.5 w-3.5 text-violet-400" />
                  {provider.name}
                </span>
              ))}
            </div>
          </div>
        </section>

        {/* Features */}
        <Section id="features" label="Features" title="Everything between the video and the upload box">
          <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((feature) => {
              const Icon = feature.icon;
              return (
                <div
                  key={feature.title}
                  className={`relative overflow-hidden rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-surface)] p-6 transition-colors hover:border-[var(--landing-border)] hover:bg-[var(--landing-surface)] ${
                    feature.wide ? 'md:col-span-2' : ''
                  } ${feature.accent ? 'border-violet-400/30 bg-violet-500/[0.07]' : ''}`}
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--landing-border)] bg-[var(--landing-surface)] text-violet-300">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-lg font-semibold text-[var(--landing-text)]">{feature.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--landing-muted)] font-semibold">{feature.body}</p>
                </div>
              );
            })}
          </div>
        </Section>

        {/* How it works + providers */}
        <Section id="how" label="How it works" title="From upload to publish, four clear steps">
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((step) => (
              <div key={step.n} className="relative rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-surface)] p-5">
                <span className="text-xs font-mono font-semibold text-[var(--landing-label)]">{step.n}</span>
                <h3 className="mt-3 font-semibold text-[var(--landing-text)]">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--landing-muted)] font-semibold">{step.body}</p>
              </div>
            ))}
          </div>

<div id="providers" className="mt-16 scroll-mt-24">
            <h3 className="text-xl font-semibold text-[var(--landing-text)]">Providers</h3>
            <p className="mt-2 max-w-2xl text-sm text-[var(--landing-muted)] font-semibold">
              Same pipeline, different model. Only how audio and JSON are sent differs.
            </p>
            <div className="mt-6 overflow-hidden rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-panel)]">
              {PROVIDERS.map((provider) => (
                <div
                  key={provider.name}
                  className="grid gap-1 border-b border-[var(--landing-border)] px-5 py-4 last:border-0 sm:grid-cols-[180px_1fr_auto] sm:items-center sm:gap-6"
                >
                  <div className="flex items-center gap-2 font-medium text-[var(--landing-text)]">
                    <provider.icon className="h-4 w-4 text-violet-400" />
                    {provider.name}
                  </div>
                  <p className="text-sm text-[var(--landing-muted)] font-semibold">{provider.detail}</p>
                  <span className="hidden text-xs text-[var(--landing-muted)] font-medium sm:block">Local-first</span>
                </div>
              ))}
            </div>
          </div>
        </Section>

        {/* Use cases */}
        <Section id="use-cases" label="Use cases" title="Made for long-form, not clips">
          <div className="mt-10 grid gap-4 md:grid-cols-3">
            {USE_CASES.map((useCase) => {
              const Icon = useCase.icon;
              return (
                <div
                  key={useCase.title}
                  className="rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-surface)] p-6 transition-colors hover:border-[var(--landing-border)]"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--landing-surface)] text-[var(--landing-label)]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 font-semibold text-[var(--landing-text)]">{useCase.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--landing-muted)] font-semibold">{useCase.body}</p>
                </div>
              );
            })}
          </div>
        </Section>

        {/* FAQ */}
        <Section id="faq" label="FAQ" title="Questions, answered">
          <div className="mx-auto mt-10 max-w-3xl divide-y divide-[var(--landing-border)] rounded-2xl border border-[var(--landing-border)] bg-[var(--landing-surface)] px-5">
            {FAQ.map((item) => (
              <details key={item.q} className="landing-faq py-4">
                <summary className="flex cursor-pointer items-center justify-between gap-4 text-left font-medium text-[var(--landing-text)]">
                  {item.q}
                  <ChevronDown className="landing-chevron h-4 w-4 shrink-0 text-[var(--landing-muted)] font-medium transition-transform" />
                </summary>
                <p className="mt-2 max-w-3xl text-sm leading-relaxed text-[var(--landing-muted)] font-semibold">{item.a}</p>
              </details>
            ))}
          </div>
        </Section>

        {/* Final CTA */}
        <section className="mx-auto w-full max-w-6xl px-5 pb-20 sm:px-8">
          <div className="relative overflow-hidden rounded-3xl border border-[var(--landing-border)] bg-gradient-to-br from-violet-600/25 via-[var(--landing-surface)] to-cyan-500/15 px-6 py-14 text-center sm:px-12">
            <div
              aria-hidden="true"
              className="absolute inset-0 opacity-40"
              style={{
                backgroundImage:
                  'linear-gradient(to right, rgba(255,255,255,0.08) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.08) 1px, transparent 1px)',
                backgroundSize: '48px 48px',
                maskImage: 'radial-gradient(ellipse 70% 70% at 50% 50%, black, transparent)',
                WebkitMaskImage: 'radial-gradient(ellipse 70% 70% at 50% 50%, black, transparent)',
              }}
            />
            <div className="relative">
              <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
                Your next video already has the structure.
                <span className="bg-gradient-to-r from-[var(--landing-gradient-from)] to-[var(--landing-gradient-to)] bg-clip-text text-transparent">
                  {' '}
                  Let us find it.
                </span>
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-sm text-[var(--landing-muted)] font-semibold sm:text-base">
                Upload a long-form video and get validated YouTube SEO metadata in one pipeline.
              </p>
              <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link
                  to="/new-analysis"
                  className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-violet-500 to-cyan-500 px-6 py-3 text-sm font-semibold text-[#0a0a12]"
                >
                  Start a new analysis
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to={ROUTES.dashboard}
                  className="inline-flex items-center gap-2 rounded-full border border-[var(--landing-border)] bg-[var(--landing-surface)] px-6 py-3 text-sm font-medium text-[var(--landing-text)] hover:bg-[var(--landing-surface)]"
                >
                  Open the dashboard
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[var(--landing-border)] bg-[var(--landing-bg)]">
        <div className="mx-auto w-full max-w-6xl px-5 py-8 sm:px-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2.5">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500 to-cyan-400 text-[#0a0a12]">
                <Youtube className="h-3.5 w-3.5" />
              </span>
              <div>
                <p className="text-sm font-semibold">YouTube SEO Studio</p>
                <p className="text-xs text-[var(--landing-muted)] font-medium">
                  Local-first AI YouTube SEO. Binds to 127.0.0.1. No accounts, no analytics.
                </p>
              </div>
            </div>
            <nav className="flex flex-wrap items-center gap-4 text-xs text-[var(--landing-muted)] font-medium">
              <Link to={ROUTES.dashboard} className="hover:text-[var(--landing-text)]">
                Dashboard
              </Link>
              <Link to="/new-analysis" className="hover:text-[var(--landing-text)]">
                New analysis
              </Link>
              <a href="#features" className="hover:text-[var(--landing-text)]">
                Features
              </a>
              <a href="#faq" className="hover:text-[var(--landing-text)]">
                FAQ
              </a>
            </nav>
          </div>
          <div className="mt-6 flex flex-col gap-2 border-t border-[var(--landing-border)] pt-4 text-[11px] text-[var(--landing-muted)] font-medium sm:flex-row sm:items-center sm:justify-between">
            <p>© {new Date().getFullYear()} YouTube SEO Studio. Built with FastAPI, React and AI providers.</p>
            <p className="flex items-center gap-1.5">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400/80" /> Your files never leave your machine
              except the audio chunk sent to the AI provider.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}