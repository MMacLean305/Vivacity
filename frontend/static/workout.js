const activeSessionKey = 'vivacity.activeSessionId'
let currentSessionId = sessionStorage.getItem(activeSessionKey)
let selectedExercise = null
let exerciseSearchTimer = null

function csrfHeaders(json = false) {
    const headers = {'X-CSRFToken': window.csrfToken}
    if (json) headers['Content-Type'] = 'application/json'
    return headers
}

function showEmptyMessage(list, message) {
    const item = document.createElement('li')
    item.className = 'empty'
    item.textContent = message
    list.appendChild(item)
}

function setSessionActive(active) {
    document.getElementById('session-start').classList.toggle('hidden', active)
    document.getElementById('active-session').classList.toggle('hidden', !active)
}

async function loadActiveSession() {
    if (!currentSessionId) {
        setSessionActive(false)
        return
    }

    const response = await fetch(`/api/sessions/${currentSessionId}`)
    if (response.status === 404) {
        sessionStorage.removeItem(activeSessionKey)
        currentSessionId = null
        setSessionActive(false)
        return
    }
    if (!response.ok) {
        document.getElementById('session-start-error').textContent =
            'Could not load the active session. Please refresh and try again.'
        return
    }

    const session = await response.json()
    document.getElementById('session-start-error').textContent = ''
    setSessionActive(true)
    document.getElementById('active-session-date').textContent =
        new Date(session.date).toLocaleString('en-US', {dateStyle: 'medium', timeStyle: 'short'})
    const list = document.getElementById('session-exercises')
    list.replaceChildren()
    if (session.exercises.length === 0) {
        showEmptyMessage(list, 'Add your first exercise to this session.')
    }
    for (const exercise of session.exercises) {
        const item = document.createElement('li')
        item.className = 'summary-row'
        item.textContent = `${exercise.name} · ${exercise.sets} x ${exercise.reps} @ ${exercise.weight} lb`
        list.appendChild(item)
    }
}

document.getElementById('start-session-btn').addEventListener('click', async () => {
    const button = document.getElementById('start-session-btn')
    button.disabled = true
    const response = await fetch('/api/sessions', {
        method: 'POST',
        headers: csrfHeaders()
    })
    button.disabled = false
    if (!response.ok) {
        document.getElementById('session-start-error').textContent = 'Could not start a session. Please try again.'
        return
    }

    document.getElementById('session-start-error').textContent = ''
    const session = await response.json()
    currentSessionId = session.id
    sessionStorage.setItem(activeSessionKey, currentSessionId)
    await loadActiveSession()
})

document.getElementById('finish-session-btn').addEventListener('click', () => {
    sessionStorage.removeItem(activeSessionKey)
    currentSessionId = null
    setSessionActive(false)
})

document.getElementById('exercise-search').addEventListener('input', event => {
    selectedExercise = null
    clearTimeout(exerciseSearchTimer)
    const query = event.target.value.trim()
    const results = document.getElementById('exercise-results')
    results.replaceChildren()
    if (!query) return

    exerciseSearchTimer = setTimeout(async () => {
        const response = await fetch(`/api/exercises?search=${encodeURIComponent(query)}`)
        if (!response.ok) {
            showEmptyMessage(results, 'Exercise search failed.')
            return
        }

        const exercises = await response.json()
        if (event.target.value.trim() !== query) return
        if (exercises.length === 0) {
            showEmptyMessage(results, 'No exercises found.')
            return
        }

        for (const exercise of exercises) {
            const item = document.createElement('li')
            item.className = 'result-row'
            item.textContent = `${exercise.name} · ${exercise.muscle_group}`
            item.addEventListener('click', () => {
                selectedExercise = exercise
                for (const result of results.children) result.classList.remove('selected')
                item.classList.add('selected')
            })
            results.appendChild(item)
        }
    }, 250)
})

document.getElementById('exercise-save').addEventListener('click', async () => {
    const error = document.getElementById('exercise-error')
    error.textContent = ''
    if (!currentSessionId) {
        error.textContent = 'Start a session first.'
        return
    }
    if (!selectedExercise) {
        error.textContent = 'Choose an exercise from the search results.'
        return
    }

    const response = await fetch('/api/exercise-logs', {
        method: 'POST',
        headers: csrfHeaders(true),
        body: JSON.stringify({
            session_id: Number(currentSessionId),
            exercise_id: selectedExercise.id,
            sets: Number(document.getElementById('exercise-sets').value),
            reps: Number(document.getElementById('exercise-reps').value),
            weight: Number(document.getElementById('exercise-weight').value)
        })
    })
    if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        error.textContent = data.error || 'Could not add this exercise.'
        return
    }

    document.getElementById('exercise-search').value = ''
    document.getElementById('exercise-results').replaceChildren()
    document.getElementById('exercise-sets').value = ''
    document.getElementById('exercise-reps').value = ''
    document.getElementById('exercise-weight').value = ''
    selectedExercise = null
    await loadActiveSession()
})

loadActiveSession()
