import { useState } from 'react';

import { DashboardPage } from '@/features/dashboard';
import { AboutPage } from './pages/AboutPage';
import { AppShell } from './layout/AppShell';

export function App() {
  const [aboutOpen, setAboutOpen] = useState(false);
  return (
    <AppShell aboutOpen={aboutOpen} onAboutToggle={() => setAboutOpen((open) => !open)}>
      <DashboardPage />
      <AboutPage hidden={!aboutOpen} />
    </AppShell>
  );
}
