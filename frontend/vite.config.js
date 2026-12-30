import path from 'path'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

export default defineConfig({
	plugins: [
		frappeui({
			frontendRoute: '/yuva-champions-league',
			buildConfig: {
				outDir: '../yuva/public/frontend',
				baseUrl: '/assets/yuva/frontend/',
				indexHtmlPath: '../yuva/www/yuva-champions-league.html',
			},
		}),
		vue(),
	],
	resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
	build: { chunkSizeWarningLimit: 1500, target: 'es2020' },
})
