
<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff, Sprout } from 'lucide-vue-next'
import { ApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'

const router = useRouter()
const route = useRoute()
const auth = useAuth()

const email = ref('')
const password = ref('')
const showPassword = ref(false)
const errorMessage = ref('')
const registered = ref(route.query.registered === 'true')

async function submit(): Promise<void> {
  errorMessage.value = ''
  registered.value = false

  if (route.query.registered) {
    await router.replace({ name: 'login' })
  }

  try {
    await auth.login({
      email: email.value.trim(),
      password: password.value,
    })

    const redirect = typeof route.query.redirect === 'string'
      ? route.query.redirect
      : '/'

    await router.replace(redirect)
  } catch (error) {
    errorMessage.value = error instanceof ApiError
      ? error.message
      : 'Unable to sign in. Please try again.'
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="auth-card">
      <div class="mb-8 text-center">
        <div class="brand-mark mx-auto !h-12 !w-12 !rounded-2xl">
          <Sprout :size="26" />
        </div>

        <h1 class="mt-5 text-2xl font-semibold tracking-tight">
          Welcome back
        </h1>

        <p class="mt-2 text-sm muted">
          Sign in to continue to your Root AI workspace.
        </p>
      </div>

      <div
        v-if="registered"
        class="form-success mb-5"
      >
        Your account was created successfully. Please sign in.
      </div>

      <div
        v-if="errorMessage"
        class="form-error mb-5"
        role="alert"
      >
        {{ errorMessage }}
      </div>

      <form
        class="space-y-5"
        @submit.prevent="submit"
      >
        <div>
          <label
            for="email"
            class="form-label"
          >Email address</label>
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
          >Password</label>

          <div class="relative">
            <input
              id="password"
              v-model="password"
              class="form-input pr-12"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Enter your password"
              autocomplete="current-password"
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
        </div>

        <button
          type="submit"
          class="primary-button w-full"
          :disabled="auth.isLoading.value"
        >
          <span v-if="auth.isLoading.value">Signing in...</span>
          <span v-else>Sign in</span>
          <ArrowRight
            v-if="!auth.isLoading.value"
            :size="16"
          />
        </button>
      </form>

      <p class="mt-7 text-center text-sm muted">
        Don't have an account?
        <RouterLink
          to="/register"
          class="font-semibold text-[var(--accent)] hover:underline"
        >
          Create account
        </RouterLink>
      </p>
    </section>

    <p class="auth-footer">
      Intelligence, grounded at the root.
    </p>
  </main>
</template>
