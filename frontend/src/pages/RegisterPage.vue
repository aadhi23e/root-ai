<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff, Sprout } from 'lucide-vue-next'
import { ApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'

const router = useRouter()
const auth = useAuth()

const displayName = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const showPassword = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const passwordsMatch = computed(
  () => password.value === confirmPassword.value,
)

async function submit(): Promise<void> {
  errorMessage.value = ''
  successMessage.value = ''

  if (!passwordsMatch.value) {
    errorMessage.value = 'Passwords do not match.'
    return
  }

  if (password.value.length < 12) {
    errorMessage.value = 'Password must contain at least 12 characters.'
    return
  }

  try {
    await auth.register({
      display_name: displayName.value.trim(),
      email: email.value.trim(),
      password: password.value,
    })

    successMessage.value =
      'Your account has been created. You can now sign in.'

    await router.replace({
      path: '/login',
      query: { registered: 'true' },
    })
  } catch (error) {
    if (error instanceof ApiError) {
      errorMessage.value = error.message
    } else {
      errorMessage.value = 'Unable to create your account. Please try again.'
    }
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="auth-card">
      <div class="mb-7 text-center">
        <div class="brand-mark mx-auto !h-12 !w-12 !rounded-2xl">
          <Sprout :size="26" />
        </div>

        <h1 class="mt-5 text-2xl font-semibold tracking-tight">
          Create your account
        </h1>

        <p class="mt-2 text-sm muted">
          Start building your AI workspace.
        </p>
      </div>

      <div
        v-if="errorMessage"
        class="form-error mb-5"
        role="alert"
      >
        {{ errorMessage }}
      </div>

      <div
        v-if="successMessage"
        class="form-success mb-5"
      >
        {{ successMessage }}
      </div>

      <form
        class="space-y-4"
        @submit.prevent="submit"
      >
        <div>
          <label
            for="display-name"
            class="form-label"
          >
            Display name
          </label>

          <input
            id="display-name"
            v-model="displayName"
            class="form-input"
            type="text"
            placeholder="Your name"
            autocomplete="name"
            minlength="2"
            maxlength="100"
            required
          >
        </div>

        <div>
          <label
            for="email"
            class="form-label"
          >
            Email address
          </label>

          <input
            id="email"
            v-model="email"
            class="form-input"
            type="email"
            placeholder="you@example.com"
            autocomplete="email"
            required
          >
        </div>

        <div>
          <label
            for="password"
            class="form-label"
          >
            Password
          </label>

          <div class="relative">
            <input
              id="password"
              v-model="password"
              class="form-input pr-12"
              :type="showPassword ? 'text' : 'password'"
              placeholder="At least 12 characters"
              autocomplete="new-password"
              minlength="12"
              maxlength="128"
              required
            >

            <button
              type="button"
              class="password-toggle"
              :aria-label="showPassword ? 'Hide password' : 'Show password'"
              @click="showPassword = !showPassword"
            >
              <EyeOff
                v-if="showPassword"
                :size="17"
              />
              <Eye
                v-else
                :size="17"
              />
            </button>
          </div>

          <p class="mt-2 text-[11px] subtle">
            Include uppercase, lowercase and numeric characters.
          </p>
        </div>

        <div>
          <label
            for="confirm-password"
            class="form-label"
          >
            Confirm password
          </label>

          <input
            id="confirm-password"
            v-model="confirmPassword"
            class="form-input"
            type="password"
            placeholder="Re-enter your password"
            autocomplete="new-password"
            required
          >

          <p
            v-if="confirmPassword && !passwordsMatch"
            class="mt-2 text-xs text-[var(--danger)]"
          >
            Passwords do not match.
          </p>
        </div>

        <button
          type="submit"
          class="primary-button w-full"
          :disabled="auth.isLoading.value"
        >
          <span v-if="auth.isLoading.value">Creating account...</span>
          <span v-else>Create account</span>
          <ArrowRight
            v-if="!auth.isLoading.value"
            :size="16"
          />
        </button>
      </form>

      <p class="mt-6 text-center text-sm muted">
        Already have an account?
        <RouterLink
          to="/login"
          class="font-semibold text-[var(--accent)] hover:underline"
        >
          Sign in
        </RouterLink>
      </p>
    </section>

    <p class="auth-footer">
      Intelligence, grounded at the root.
    </p>
  </main>
</template>