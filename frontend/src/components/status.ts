import type { StringKey } from '../i18n';

/** Human label for the status code stored per year (raw flags are shown alongside, never replaced). */
export function statusLabel(code: string, t: (k: StringKey) => string): string {
  switch (code) {
    case 'A':
      return t('official');
    case 'X':
      return t('external');
    case 'E':
      return t('estimated');
    case 'I':
      return t('imputed');
    case 'U':
      return t('lowReliability');
    case 'D':
      return t('derived');
    case 'S':
      return t('suppressed');
    case '-':
    case '.':
      return t('missingValue');
    default:
      return code;
  }
}
