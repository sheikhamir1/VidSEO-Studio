import { Link, Outlet } from 'react-router-dom';

import { ROUTES } from '../../constants';
import { useThemeStore } from '../../stores/themeStore';
import { ToastViewport } from '../ui/ToastViewport';
import { Sidebar } from './Sidebar';
import { TopBar } from './TopBar';

/** Application frame: sidebar + top bar + routed content. */
export function AppShell() {
  const resolved = useThemeStore((state) => state.resolved);

  return (
    <div className="relative flex isolate min-h-screen bg-bg">
      {resolved === 'dark' && (
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
          <div
            className="absolute inset-0 opacity-[0.25]"
            style={{
              backgroundImage:
                'linear-gradient(to right, rgba(255,255,255,0.05) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.05) 1px, transparent 1px)',
              backgroundSize: '64px 64px',
              maskImage: 'radial-gradient(ellipse 80% 60% at 50% 0%, black 30%, transparent 100%)',
              WebkitMaskImage: 'radial-gradient(ellipse 80% 60% at 50% 0%, black 30%, transparent 100%)',
            }}
          />
          <div className="absolute -top-40 left-1/2 h-[36rem] w-[44rem] -translate-x-1/2 rounded-full bg-violet-600/15 blur-[120px]" />
          <div className="absolute -top-24 left-[18%] h-[24rem] w-[24rem] rounded-full bg-cyan-500/10 blur-[120px]" />
        </div>
      )}
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col bg-bg">
        <TopBar />
        <main className="mx-auto w-full max-w-[1400px] flex-1 bg-bg px-4 py-5 sm:px-6 sm:py-6">
          <Outlet />
        </main>
        <footer className="border-t border-border px-4 py-4 text-center text-xs text-muted sm:px-6">
          <p>
            Runs entirely on your machine. Video files are never uploaded to the AI provider - only
            extracted audio chunks are sent. ·{' '}
            <Link to={ROUTES.landing} className="underline-offset-2 hover:text-content">
              Landing page
            </Link>
          </p>
        </footer>
      </div>
      <ToastViewport />
    </div>
  );
}

export default AppShell;
