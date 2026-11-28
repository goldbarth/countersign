import withNuxt from './.nuxt/eslint.config.mjs'

export default withNuxt({
  // Prettier owns formatting, including void elements.
  rules: { 'vue/html-self-closing': 'off' },
})
