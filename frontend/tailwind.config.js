import defaultTheme from 'tailwindcss/defaultTheme'
import frappeUIPreset, { content } from 'frappe-ui/tailwind'

const colors = {
	main: 'var(--main)',
	second: 'var(--second)',
	// Light tints of the two season colours, see style.css
	mist: 'var(--mist)',
	glow: 'var(--glow)',
	coal: '#14251b',
	muted: '#45594c',
	line: '#cddbce',
	edge: '#6f8475',
	soft: '#edf6e6',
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
