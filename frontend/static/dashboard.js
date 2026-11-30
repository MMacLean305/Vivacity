let currentSessionId = null

//Header and Welcome
async function loadName(){
    const res = await fetch('/api/me')
    if (!res.ok) return
    const user = await res.json()
    const name = document.getElementById('welcome-name') // sets name to welcome name element
    name.textContent = user.username + '!'

}

//Session Log (first written)
async function loadSessions(){
    const res = await fetch('/api/sessions') //session data in res
    if (!res.ok) return // check if server replies, if not dont load sessions

    const sessions = await res.json() //session data in sessions as list
    const list = document.getElementById('session-list') // list = session-list
    list.innerHTML = '' //sets list to empty

    for(const s of sessions){ // of gives items, in gives index
        const li = document.createElement('li')
        const date = new Date(s.date + 'Z').toLocaleString('en-US', { 
            month: 'short',
            day: 'numeric',
            hour: 'numeric',
            minute: '2-digit'
        })
        li.textContent = date + ' - ' + s.exercise_count + ' exercises'
        list.appendChild(li)
    }
}

document.getElementById('logout-btn').addEventListener('click', async () => {
    const res = await fetch('/logout', {method: 'POST'})
    if (!res.ok) return
    window.location.href = '/login'
})

document.getElementById('start-session-btn').addEventListener('click', async () => {
    const res = await fetch('/api/sessions', {method: 'POST'})
    if (!res.ok) return

    const response = await res.json()

    currentSessionId = response.session_id

    //Claude
    document.getElementById('session-panel-title').textContent = 'Session in Progress'
    document.getElementById('session-exercises').innerHTML = '<li class="loading">No exercises...</li>'
    document.getElementById('session-panel').classList.remove('hidden')

    loadSessions()
})

//Add exercise (and cancel)
 function addExercise(){
    const addbtn = document.getElementById('add-exercise-btn')
    const modal = document.getElementById('exercise-modal')
    const cancelbtn = document.getElementById('exercise-cancel')
    const savebtn = document.getElementById('exercise-save')
    const exerciseInputs = document.getElementById('exercise-search')
    const setsInputs = document.getElementById('exercise-sets')
    const repsInputs = document.getElementById('exercise-reps')
    const weightInputs = document.getElementById('exercise-weight')
    const list = document.getElementById('exercise-results')
    const error = document.getElementById('exercise-error')
    let selectedExercise = null

    function clearModal(){
        selectedExercise = null
        exerciseInputs.value = ''
        setsInputs.value = ''
        repsInputs.value = ''
        weightInputs.value = ''
        list.innerHTML = ''
        error.textContent = ''
    }

    addbtn.addEventListener('click', () => {
        if (currentSessionId == null){
            alert('Start a session first!')
            return
        }
        modal.classList.remove('hidden')
    })

    cancelbtn.addEventListener('click', () => {
        modal.classList.add('hidden')
        clearModal()
    })

    exerciseInputs.addEventListener('input', async () => {
        selectedExercise = null
        const search = exerciseInputs.value.trim()
        list.innerHTML = ''
        if (search === '') return

        const res = await fetch('/api/exercises?search=' + encodeURIComponent(search))
        if (!res.ok) return
        const exercises = await res.json()
        if (exerciseInputs.value.trim() !== search) return

        list.innerHTML = ''
        if (exercises.length === 0){
            const li = document.createElement('li')
            li.className = 'empty'
            li.textContent = 'No exercises found'
            list.appendChild(li)
            return
        }

        for (const ex of exercises){
            const li = document.createElement('li')
            li.className = 'result-row'

            const name = document.createElement('div')
            name.className = 'row-title'
            name.textContent = ex.name

            const muscle = document.createElement('div')
            muscle.className = 'row-sub'
            muscle.textContent = ex.muscle_group

            li.appendChild(name)
            li.appendChild(muscle)

            li.addEventListener('click', () => {
                selectedExercise = ex
                for (const row of list.children){
                    row.classList.remove('selected')
                }
                li.classList.add('selected')
            })

            list.appendChild(li)
        }
    })

    savebtn.addEventListener('click', async () => {
        error.textContent = ''

        if (selectedExercise === null){
            error.textContent = 'Pick an exercise from the results'
            return
        }

        const set = Number(setsInputs.value)
        const rep = Number(repsInputs.value)
        const weights = Number(weightInputs.value)

        const res = await fetch('/api/exercise-logs', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                exercise_id: selectedExercise.id,
                sets: set,
                reps: rep,
                weight: weights,
                session_id: currentSessionId
            })
        })

        if (!res.ok){
            const data = await res.json().catch(() => ({}))
            error.textContent = data.error || 'Could not save exercise'
            return
        }

        const sessionList = document.getElementById('session-exercises')
        const loading = sessionList.querySelector('.loading')
        if (loading) loading.remove()

        const li = document.createElement('li')
        li.className = 'exercise-row'

        const title = document.createElement('span')
        title.className = 'row-title'
        title.textContent = selectedExercise.name

        const info = document.createElement('span')
        info.className = 'row-sub'
        info.textContent = set + ' x ' + rep + ' @ ' + weights

        li.appendChild(title)
        li.appendChild(info)
        sessionList.appendChild(li)

        modal.classList.add('hidden')
        clearModal()
        loadSessions()
    })
}


//calling all functions (dashboard html loads dashboard.js)
loadName()
loadSessions()
addExercise()