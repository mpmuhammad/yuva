import { createRouter, createWebHistory } from 'vue-router'
import { app, login, start } from '@/api'

const committee = (name) => () => import(`./pages/committee/${name}.vue`)

const router = createRouter({
	history: createWebHistory('/league'),
	scrollBehavior: (_to, _from, saved) => saved || { top: 0 },
	routes: [
		{ path: '/', component: () => import('./pages/Live.vue') },
		{ path: '/match/:name', component: () => import('./pages/Match.vue'), props: true },
		{ path: '/table', component: () => import('./pages/Table.vue') },
		// After the login page: open the page that fits the person
		{ path: '/start', meta: { login: true }, component: { render: () => null } },
		{ path: '/unit', meta: { login: true }, component: () => import('./pages/Unit.vue') },
		{ path: '/team/:token', component: () => import('./pages/Team.vue'), props: true },
		{ path: '/team/:token/:no', component: () => import('./pages/Member.vue'), props: true },
		// Addresses of the first version
		{ path: '/register', redirect: '/unit' },
		{ path: '/sign-in', redirect: '/start' },
		{ path: '/branch/:rest(.*)*', redirect: '/unit' },
		{ path: '/score', meta: { login: true }, component: () => import('./pages/Scores.vue') },
		{ path: '/score/:name', meta: { login: true }, component: () => import('./pages/Score.vue'), props: true },
		{
			path: '/committee',
			meta: { login: true },
			component: committee('Committee'),
			children: [
				{ path: '', component: committee('Verify') },
				{ path: 'units', component: committee('Units') },
				{ path: 'teams', component: committee('Teams') },
				{ path: 'draw', component: committee('Draw') },
				{ path: 'people', component: committee('People') },
				{ path: 'settings', component: committee('Settings') },
			],
		},
		{ path: '/:rest(.*)*', redirect: '/' },
	],
})

router.beforeEach(async (to) => {
	if (!to.meta.login) return
	await start().catch(() => {})
	if (!app.ready) return
	if (!app.me.user) {
		login(to.fullPath)
		return false
	}
	if (to.path === '/start') return app.me.unit ? '/unit' : app.me.committee ? '/committee' : app.me.scorer ? '/score' : '/'
})

export default router
