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
        li = document.createElement('li')
        li.textContent = s.date + ' - ' + s.exercise_count + ' exercises'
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
 function  addExercise(){
    const addbtn = document.getElementById('add-exercise-btn')
    const modal = document.getElementById('exercise-modal')
    const cancelbtn = document.getElementById('exercise-cancel')
    const savebtn = document.getElementById('exercise-save')
    addbtn.addEventListener('click', () => {  
        if (currentSessionId == null){  
            alert('Start a session first!')
            return
        }
        modal.classList.remove('hidden') 
    })
    cancelbtn.addEventListener('click',() =>{
        modal.classList.add('hidden')
    })
    savebtn.addEventListener('click', async() => {
        const setsInputs = document.getElementById('exercise-sets')
        const repsInputs = document.getElementById('exercise-reps')
        const weightInputs = document.getElementById('exercise-weight')
        const sets = setsInput.value
        const reps = repsInput.value
        const weight = weightInput.value
        modal.classList.add('hidden')
    })
}


//calling all functions (dashboard html loads dashboard.js)
loadName()
loadSessions()
addExercise()