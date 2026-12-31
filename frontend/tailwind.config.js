import defaultTheme from 'tailwindcss/defaultTheme'
import frappeUIPreset, { content } from 'frappe-ui/tailwind'

const colors = {
	main: 'var(--main)',
	second: 'var(--second)',
	// Light tints of the two season colours, see style.css
	mist: 'var(--mist)',
	glow: 'var(--glow)',
	coal: '#241a22',
	muted: '#5f5360',
	line: '#e4dae3',
	edge: '#8a7a8a',
	soft: 'var(--soft)',
	bad: '#b3261e',
}

export default {
	presets: [frappeUIPreset],
	content: ['./index.html', './src/**/*.{vue,js}', ...(Array.isArray(content) ? content : [])],
	theme: {
		extend: {
			// Frappe UI renames the corner sizes; these screens use Tailwind's own names.
			borderRadius: defaultTheme.borderRadius,
			fontWeight: defaultTheme.fontWeight,
			// Frappe UI keeps separate lists for text, background and border colours.
			colors,
			textColor: colors,
			backgroundColor: colors,
			borderColor: colors,
		},
	},
}
