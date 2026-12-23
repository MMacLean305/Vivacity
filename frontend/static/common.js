window.Vivacity = {
    currentPreferences: null,

    csrfHeaders(includeJson = false) {
        const headers = {
            'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content
        }
        if (includeJson) headers['Content-Type'] = 'application/json'
        return headers
    },

    applyPreferences(preferences) {
        this.currentPreferences = preferences
        document.documentElement.dataset.contrast = preferences.contrast
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
        const useDarkTheme = preferences.theme === 'dark'
            || (preferences.theme === 'system' && prefersDark)
        document.documentElement.dataset.theme = useDarkTheme ? 'dark' : 'light'
    },

    async loadPreferences() {
        const response = await fetch('/api/preferences')
        const preferences = await response.json()
        if (!response.ok) {
            throw new Error(preferences.error || 'Could not load preferences.')
        }
        this.applyPreferences(preferences)
        return preferences
    },

    localDateString(date = new Date()) {
        const year = date.getFullYear()
        const month = String(date.getMonth() + 1).padStart(2, '0')
        const day = String(date.getDate()).padStart(2, '0')
        return `${year}-${month}-${day}`
    },

    showEmptyMessage(list, message) {
        const item = document.createElement('li')
        item.className = 'empty'
        item.textContent = message
        list.appendChild(item)
    }
}

window.Vivacity.preferencesReady = window.Vivacity.loadPreferences()
window.Vivacity.preferencesReady.catch(error => {
    console.error('Could not load preferences:', error)
})

window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', event => {
    const preferences = window.Vivacity.currentPreferences
    if (preferences && preferences.theme === 'system') {
        document.documentElement.dataset.theme = event.matches ? 'dark' : 'light'
    }
})
