import { createRouter, createWebHistory } from 'vue-router'

const committee = (name) => () => import(`./pages/committee/${name}.vue`)

export default createRouter({
	history: createWebHistory('/league'),
	scrollBehavior: (_to, _from, saved) => saved || { top: 0 },
	routes: [
		{ path: '/', component: () => import('./pages/Live.vue') },
		{ path: '/match/:name', component: () => import('./pages/Match.vue'), props: true },
		{ path: '/table', component: () => import('./pages/Table.vue') },
		{ path: '/sign-in', component: () => import('./pages/SignIn.vue') },
		{ path: '/unit', component: () => import('./pages/Unit.vue') },
		{ path: '/team/:token', component: () => import('./pages/Team.vue'), props: true },
		{ path: '/team/:token/:no', component: () => import('./pages/Member.vue'), props: true },
		// Addresses of the first version
		{ path: '/register', redirect: '/unit' },
		{ path: '/branch/:rest(.*)*', redirect: '/unit' },
		{ path: '/score', component: () => import('./pages/Scores.vue') },
		{ path: '/score/:name', component: () => import('./pages/Score.vue'), props: true },
		{
			path: '/committee',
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
