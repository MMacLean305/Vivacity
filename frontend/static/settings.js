(() => {
    const form = document.querySelector('[data-preferences-form]')
    if (!form) return

    const controls = Array.from(form.querySelectorAll('[data-preference]'))
    const status = document.getElementById('preferences-status')
    const resetButton = document.getElementById('reset-preferences')
    let preferencesLoaded = false

    function setStatus(message, isError = false) {
        status.textContent = message
        if (isError) {
            status.dataset.state = 'error'
        } else {
            delete status.dataset.state
        }
    }

    function setControlsDisabled(disabled) {
        controls.forEach(control => {
            control.disabled = disabled
        })
        if (resetButton) resetButton.disabled = disabled
    }

    function syncControls(preferences) {
        controls.forEach(control => {
            control.value = preferences[control.dataset.preference]
        })
    }

    async function readResponse(response) {
        let body
        try {
            body = await response.json()
        } catch (_error) {
            throw new Error('The server returned an invalid response.')
        }
        if (!response.ok) {
            throw new Error(body.error || 'Could not save preferences.')
        }
        return body
    }

    async function initialize() {
        setControlsDisabled(true)
        setStatus('Loading preferences...')
        try {
            const preferences = await window.Vivacity.preferencesReady
            syncControls(preferences)
            preferencesLoaded = true
            setStatus('')
        } catch (error) {
            setStatus(error.message, true)
        } finally {
            setControlsDisabled(!preferencesLoaded)
        }
    }

    controls.forEach(control => {
        control.addEventListener('change', async () => {
            const key = control.dataset.preference
            const previousValue = window.Vivacity.currentPreferences
                ? window.Vivacity.currentPreferences[key]
                : ''
            setControlsDisabled(true)
            setStatus('Saving...')
            try {
                const response = await fetch(control.dataset.endpoint, {
                    method: 'PATCH',
                    headers: window.Vivacity.csrfHeaders(true),
                    body: JSON.stringify({ [key]: control.value })
                })
                await readResponse(response)
                const preferences = {
                    ...window.Vivacity.currentPreferences,
                    [key]: control.value
                }
                window.Vivacity.applyPreferences(preferences)
                setStatus('Preference saved.')
            } catch (error) {
                control.value = previousValue
                setStatus(error.message, true)
            } finally {
                setControlsDisabled(!preferencesLoaded)
            }
        })
    })

    if (resetButton) {
        resetButton.addEventListener('click', async () => {
            if (!window.confirm('Reset all preferences to their defaults?')) return

            setControlsDisabled(true)
            setStatus('Resetting preferences...')
            try {
                const response = await fetch('/api/preferences/reset', {
                    method: 'POST',
                    headers: window.Vivacity.csrfHeaders()
                })
                await readResponse(response)
                const preferences = await window.Vivacity.loadPreferences()
                syncControls(preferences)
                setStatus('Preferences reset to defaults.')
            } catch (error) {
                setStatus(error.message, true)
            } finally {
                setControlsDisabled(!preferencesLoaded)
            }
        })
    }

    initialize()
})()
