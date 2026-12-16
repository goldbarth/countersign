import { flushPromises, mount } from '@vue/test-utils'
import { vi } from 'vitest'
import { defineComponent, h, KeepAlive, ref } from 'vue'
import App from '../app/app.vue'
import DictationList from '../app/components/DictationList.vue'
import DictationReview from '../app/components/DictationReview.vue'
import NewDictation from '../app/components/NewDictation.vue'
import DefaultLayout from '../app/layouts/default.vue'
import DetailPage from '../app/pages/diktate/[id].vue'
import IndexPage from '../app/pages/index.vue'
import NewPage from '../app/pages/neu.vue'

/** Supplies the Nuxt page and layout entry points in Vue component tests. */
export function mountPages(initialPath = '/') {
  const path = ref(initialPath)

  async function goTo(destination: string) {
    path.value = destination
    await flushPromises()
  }

  vi.stubGlobal('navigateTo', goTo)
  vi.stubGlobal('definePageMeta', () => undefined)
  vi.stubGlobal('useRoute', () => ({
    get path() {
      return path.value
    },
    params: { id: path.value.split('/').at(-1) },
  }))

  const NuxtPage = defineComponent(() => () => {
    const component = path.value === '/' ? IndexPage : path.value === '/neu' ? NewPage : DetailPage
    return h(KeepAlive, { exclude: 'index' }, () => h(component, { key: path.value }))
  })

  const NuxtLink = defineComponent({
    props: { to: { type: String, required: true } },
    setup(props, { slots }) {
      return () =>
        h(
          'a',
          {
            href: props.to,
            onClick(event: MouseEvent) {
              event.preventDefault()
              void goTo(props.to)
            },
          },
          slots.default?.(),
        )
    },
  })

  const app = mount(App, {
    attachTo: document.body,
    global: {
      mocks: { navigateTo: goTo },
      components: {
        NuxtLayout: DefaultLayout,
        NuxtPage,
        NuxtLink,
        DictationList,
        DictationReview,
        NewDictation,
      },
    },
  })

  return Object.assign(app, { goTo, currentPath: () => path.value })
}
