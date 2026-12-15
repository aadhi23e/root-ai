import { ref, watch } from 'vue'

export type Theme = 'dark' | 'light'

const savedTheme = localStorage.getItem('root-ai-theme')

const theme = ref<Theme>(
  savedTheme === 'light' ? 'light' : 'dark',
)

watch(
  theme,
  (value) => {
    document.documentElement.dataset.theme = value
    document.documentElement.style.colorScheme = value
    localStorage.setItem('root-ai-theme', value)
  },
  { immediate: true },
)

export function useTheme() {
  function toggleTheme(): void {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
  }

  return {
    theme,
    toggleTheme,
  }
}