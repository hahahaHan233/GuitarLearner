import { createRouter, createWebHistory } from 'vue-router'
import LibraryView from '../views/LibraryView.vue'
import SheetView from '../views/SheetView.vue'
import EditSheetView from '../views/EditSheetView.vue'
import TheoryView from '../views/TheoryView.vue'
import TheoryDetailView from '../views/TheoryDetailView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'library', component: LibraryView },
    { path: '/theory', name: 'theory', component: TheoryView },
    { path: '/theory/:slug', name: 'theory-detail', component: TheoryDetailView, props: true },
    { path: '/tabs/new', name: 'new-tab', component: EditSheetView },
    { path: '/tabs/:id', name: 'sheet', component: SheetView, props: true },
    { path: '/tabs/:id/edit', name: 'edit-tab', component: EditSheetView, props: true },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

export default router
