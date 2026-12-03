import { Moon, Sun, SunMoon } from 'lucide-react';

import { ToggleGroup } from '@/shared/ui/controls/ToggleGroup';
import { Tooltip } from '@/shared/ui/controls/Tooltip';
import { useTheme, type ThemePreference } from './ThemeProvider';
import styles from './ThemeToggle.module.css';

const choices: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
  { value: 'light', label: 'Light theme', icon: Sun },
  { value: 'dark', label: 'Dark theme', icon: Moon },
  { value: 'system', label: 'Use system theme', icon: SunMoon },
];

export function ThemeToggle() {
  const { preference, setPreference } = useTheme();
  return (
    <ToggleGroup.Root
      ariaLabel="Color theme"
      value={preference}
      onValueChange={(value) => {
        if (value === 'light' || value === 'dark' || value === 'system') {
          setPreference(value);
        }
      }}
      className={styles.toggle}
    >
      {choices.map(({ value, label, icon: Icon }) => (
        <Tooltip key={value} content={label}>
          <ToggleGroup.Item value={value} aria-label={label} className={styles.item}>
            <Icon aria-hidden="true" size={17} strokeWidth={1.8} />
          </ToggleGroup.Item>
        </Tooltip>
      ))}
    </ToggleGroup.Root>
  );
}
