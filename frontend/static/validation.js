console.log("validation.js loaded");
const form = document.getElementById('form')
const username_input = document.getElementById('username-input')
const email_input = document.getElementById('email-input')
const password_input = document.getElementById('password-input')
const repeat_password_input = document.getElementById('repeat-password-input')
const error_message = document.getElementById('error-message')
const csrfToken = document.querySelector('meta[name="csrf-token"]').content

form.addEventListener('submit', async (e) => {
    e.preventDefault()

    let errors = []

    if(email_input){
        // if email input then in signup
        errors = getSignupFormErrors(username_input.value, email_input.value, password_input.value, repeat_password_input.value)
    }else{
        //if we dont have email input then in login
        errors = getLoginFormErrors(username_input.value, password_input.value)
    }
    if(errors.length > 0){
        
        error_message.innerText = errors.join(". ")
        return
    }

    const url = email_input ? '/api/auth/register' : '/api/auth/login'
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
        },
        body: JSON.stringify({
            username: username_input.value,
            email: email_input ? email_input.value : null,
            password: password_input.value
        })
    })

    const res  = await response.json()
    if(response.ok){
        window.location.href = email_input ? '/login' : '/dashboard'
    }else{
        error_message.innerText = res.error
    }

})

function getSignupFormErrors(username,email,password,repeatPassword){
    let errors = []
    
    if(username === ''||username === null){
        errors.push('Username is required')
        username_input.parentElement.classList.add('incorrect')
    }
    if(email === ''||email === null){
        errors.push('Email is required')
        email_input.parentElement.classList.add('incorrect')
    }
    if(password === ''||password === null){
        errors.push('Password is required')
        password_input.parentElement.classList.add('incorrect')
    }
    if(password.length < 8){
        errors.push('Password must have at least 8 characters')
        password_input.parentElement.classList.add('incorrect')
    }
    if(password != repeatPassword){
        errors.push('Passwords do not match')
        repeat_password_input.parentElement.classList.add('incorrect')
    }

    return errors;
}

function getLoginFormErrors(username, password){
    let errors = []

    if(username.trim() === ''){
        errors.push('Username is required')
        username_input.parentElement.classList.add('incorrect')
    }
    if(password === ''){
        errors.push('Password is required')
        password_input.parentElement.classList.add('incorrect')
    }

    return errors
}

const allInputs = [username_input, email_input, password_input, repeat_password_input].filter(input => input != null)

allInputs.forEach(input => {
    input.addEventListener('input', () => {
        if(input.parentElement.classList.contains('incorrect')){
            input.parentElement.classList.remove('incorrect')
            error_message.innerText = ''
        }
    })
})

