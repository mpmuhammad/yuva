import { createRouter, createWebHistory } from 'vue-router'

const committee = (name) => () => import(`./pages/committee/${name}.vue`)

export default createRouter({
	history: createWebHistory('/league'),
	scrollBehavior: (_to, _from, saved) => saved || { top: 0 },
	routes: [
		{ path: '/', component: () => import('./pages/Live.vue') },
		{ path: '/match/:name', component: () => import('./pages/Match.vue'), props: true },
		{ path: '/table', component: () => import('./pages/Table.vue') },
		{ path: '/register', component: () => import('./pages/Register.vue') },
		{ path: '/sign-in', component: () => import('./pages/SignIn.vue') },
		{ path: '/branch', component: () => import('./pages/Branch.vue') },
		{ path: '/branch/team/:team', component: () => import('./pages/Team.vue'), props: true },
		{ path: '/branch/team/:team/:no', component: () => import('./pages/Player.vue'), props: true },
		{ path: '/score', component: () => import('./pages/Scores.vue') },
		{ path: '/score/:name', component: () => import('./pages/Score.vue'), props: true },
		{
			path: '/committee',
			component: committee('Committee'),
			children: [
				{ path: '', component: committee('Verify') },
				{ path: 'teams', component: committee('Teams') },
				{ path: 'draw', component: committee('Draw') },
				{ path: 'people', component: committee('People') },
				{ path: 'settings', component: committee('Settings') },
			],
		},
		{ path: '/:rest(.*)*', redirect: '/' },
	],
})
