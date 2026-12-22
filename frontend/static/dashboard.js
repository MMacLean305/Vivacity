let currentSessionId = null
let currentFoodDate = new Date()
const csrfToken = document.querySelector('meta[name="csrf-token"]').content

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
        li.className = 'session-row'
        const date = new Date(s.date + 'Z').toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: 'numeric',
            minute: '2-digit'
        })

        const title = document.createElement('div')
        title.className = 'row-title'
        title.textContent = date + ' - ' + s.exercise_count + ' exercises'
        li.appendChild(title)

        li.addEventListener('click', async () => {
            const details = li.querySelector('ul')
            if (details){
                details.remove()
                return
            }

            const res = await fetch('/api/sessions/' + s.id)
            if (!res.ok) return
            const session = await res.json()

            const ul = document.createElement('ul')

            if (session.exercises.length == 0){
                const empty = document.createElement('li')
                empty.className = 'row-sub'
                empty.textContent = 'No exercises in this session'
                ul.appendChild(empty)
            }

            for(const e of session.exercises){
                const item = document.createElement('li')
                item.className = 'row-sub'
                item.textContent = e.name + ': ' + e.sets + ' x ' + e.reps + ' @ ' + e.weight
                ul.appendChild(item)
            }

            li.appendChild(ul)
        })

        list.appendChild(li)
    }
}

//listeners 

document.getElementById('logout-btn').addEventListener('click', async () => {
    const res = await fetch('/api/auth/logout', {
        method: 'POST',
        headers: {'X-CSRFToken': csrfToken}
    })
    if (!res.ok) return
    window.location.href = '/login'
})

document.getElementById('start-session-btn').addEventListener('click', async () => {
    const res = await fetch('/api/sessions', {
        method: 'POST',
        headers: {'X-CSRFToken': csrfToken}
    })
    if (!res.ok) return

    const response = await res.json()

    currentSessionId = response.id

    //Claude
    document.getElementById('session-panel-title').textContent = 'Session in Progress'
    document.getElementById('session-exercises').innerHTML = '<li class="loading">No exercises...</li>'
    document.getElementById('session-panel').classList.remove('hidden')

    loadSessions()
})

document.getElementById('finish-session-btn').addEventListener('click', () => {
    currentSessionId = null 

    const panel = document.getElementById('session-panel')
    panel.classList.add('hidden') 

    const exercises = document.getElementById('session-exercises')
    exercises.innerHTML = '' 

    loadSessions() 
})

document.getElementById('food-prev').addEventListener('click', () => {
    currentFoodDate.setDate(currentFoodDate.getDate() - 1)
    loadFoodLog()
})

document.getElementById('food-next').addEventListener('click', () => {
    currentFoodDate.setDate(currentFoodDate.getDate() + 1)
    loadFoodLog()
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
        //claude generated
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
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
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

//Food Log
async function loadFoodLog(){
    const year = currentFoodDate.getFullYear()
    const month = String(currentFoodDate.getMonth() + 1).padStart(2, '0')
    const day = String(currentFoodDate.getDate()).padStart(2, '0')
    const dateString = year + '-' + month + '-' + day

    document.getElementById('food-date').textContent = currentFoodDate.toLocaleDateString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric'
    })

    const res = await fetch('/api/food-logs?date=' + dateString)
    if (!res.ok) return

    const foods = await res.json()
    const list = document.getElementById('food-list')
    list.innerHTML = ''

    let calories = 0
    let protein = 0
    let carbs = 0
    let fat = 0

    if (foods.length === 0){
        const li = document.createElement('li')
        li.className = 'empty'
        li.textContent = 'No foods logged'
        list.appendChild(li)
    }
    //claude generated
    for (const f of foods){
        const foodCalories = f.calories * f.servings
        calories += foodCalories
        protein += f.protein * f.servings
        carbs += f.carbs * f.servings
        fat += f.fat * f.servings

        const li = document.createElement('li')
        li.className = 'food-row'

        const info = document.createElement('div')
        info.className = 'food-info'

        const name = document.createElement('div')
        name.className = 'row-title'
        name.textContent = f.food_name

        const servings = document.createElement('div')
        servings.className = 'row-sub'
        servings.textContent = f.servings + (f.servings === 1 ? ' serving' : ' servings')

        info.appendChild(name)
        info.appendChild(servings)

        const cal = document.createElement('span')
        cal.className = 'food-cal'
        cal.textContent = Math.round(foodCalories) + ' cal'

                li.appendChild(info)
        li.appendChild(cal)
        //Claude Generated
        // edit button: ask for new servings, then save
        const editBtn = document.createElement('button')
        editBtn.className = 'btn-small'
        editBtn.textContent = 'Edit'
        editBtn.addEventListener('click', async () => {
            const input = prompt('New number of servings for ' + f.food_name + ':', f.servings)
            if (input === null) return

            const newServings = Number(input)
            if (!(newServings > 0)){
                alert('Servings must be a number above 0')
                return
            }

            const res = await fetch('/api/food-logs/' + f.id, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({id: f.id, servings: newServings})
            })
            if (res.ok){
                loadFoodLog()
            }
        })

        // delete button: remove this entry, then reload the log
        const deleteBtn = document.createElement('button')
        deleteBtn.className = 'delete-btn'
        deleteBtn.textContent = 'Delete'
        deleteBtn.addEventListener('click', async () => {
            const res = await fetch('/api/food-logs/' + f.id, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({id: f.id})
            })
            if (res.ok){
                loadFoodLog()
            }
        })

        li.appendChild(editBtn)
        li.appendChild(deleteBtn)
        list.appendChild(li)
    }

    document.getElementById('food-total-calories').textContent = Math.round(calories) + ' cal'
    document.getElementById('food-macros').textContent =
        'Protein ' + Math.round(protein) + 'g · Carbs ' + Math.round(carbs) + 'g · Fat ' + Math.round(fat) + 'g'
}
//add food
function addFood(){
    const addbtn = document.getElementById('add-food-btn')
    const modal = document.getElementById('food-modal')
    const cancelbtn = document.getElementById('food-cancel')
    const savebtn = document.getElementById('food-save')
    const foodInputs = document.getElementById('food-search')
    const servingsInputs = document.getElementById('food-servings')
    const list = document.getElementById('food-results')
    const error = document.getElementById('food-error')
    let selectedFood = null
    let timer = null

    function clearModal(){
        selectedFood = null
        foodInputs.value = ''
        servingsInputs.value = '1'
        list.innerHTML = ''
        error.textContent = ''
    }

    addbtn.addEventListener('click', () => {
        modal.classList.remove('hidden')
    })

    cancelbtn.addEventListener('click', () => {
        modal.classList.add('hidden')
        clearModal()
    })

    foodInputs.addEventListener('input', () => {
        selectedFood = null
        clearTimeout(timer)
        const search = foodInputs.value.trim()
        list.innerHTML = ''
        if (search === '') return

        timer = setTimeout(async () => {
            const res = await fetch('/api/foods?search=' + encodeURIComponent(search))
            if (foodInputs.value.trim() !== search) return
            if (!res.ok){
                error.textContent = 'Food search failed'
                return
            }
            const foods = await res.json()
            error.textContent = ''
            list.innerHTML = ''

            if (foods.length == 0){
                const li = document.createElement('li')
                li.className = 'empty'
                li.textContent = 'No foods found'
                list.appendChild(li)
                return
            }

            for (const f of foods){
                const li = document.createElement('li')
                li.className = 'result-row'

                const name = document.createElement('div')
                name.className = 'row-title'
                name.textContent = f.name

                const cal = document.createElement('div')
                cal.className = 'row-sub'
                cal.textContent = Math.round(f.calories) + ' cal'

                li.appendChild(name)
                li.appendChild(cal)

                li.addEventListener('click', () => {
                    selectedFood = f
                    for (const row of list.children){
                        row.classList.remove('selected')
                    }
                    li.classList.add('selected')
                })

                list.appendChild(li)
            }
        }, 400)
    })

    savebtn.addEventListener('click', async () => {
        error.textContent = ''

        if (selectedFood === null){
            error.textContent = 'Pick a food from the results'
            return
        }

        const servings = Number(servingsInputs.value)

        const year = currentFoodDate.getFullYear()
        const month = String(currentFoodDate.getMonth() + 1).padStart(2, '0')
        const day = String(currentFoodDate.getDate()).padStart(2, '0')
        const date = year + '-' + month + '-' + day

        const res = await fetch('/api/food-logs', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify({
                fdc_id: selectedFood.fdc_id,
                servings: servings,
                date: date
            })
        })

        if (!res.ok){
            const data = await res.json().catch(() => ({}))
            error.textContent = data.error || 'Could not save food'
            return
        }

        modal.classList.add('hidden')
        clearModal()
        loadFoodLog()
    })
}

//calling all functions (dashboard html loads dashboard.js)
loadName()
loadSessions()
addExercise()
loadFoodLog()
addFood()