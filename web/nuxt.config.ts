import { fileURLToPath } from 'node:url'
import { interfaceVersion } from './interface-version'

const appDirectory = fileURLToPath(new URL('./app', import.meta.url))

export default defineNuxtConfig({
  modules: ['@nuxt/eslint'],
  compatibilityDate: '2026-11-01',
  telemetry: false,
  typescript: { strict: true },
  app: { head: { title: 'Countersign', htmlAttrs: { lang: 'de', 'data-theme': 'light' } } },
  vite: { define: { __INTERFACE_VERSION__: JSON.stringify(interfaceVersion(appDirectory)) } },
  // The browser only talks to Nuxt, so the API needs no CORS. The port is set in the Makefile.
  routeRules: { '/api/**': { proxy: 'http://127.0.0.1:5080/**' } },
  css: ['~/assets/css/token.css', '~/assets/css/app.css'],
})
