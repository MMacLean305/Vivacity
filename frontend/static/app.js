window.csrfToken = document.querySelector('meta[name="csrf-token"]').content

fetch('/api/me')
    .then(async response => {
        if (!response.ok) throw new Error('Could not load your account.')
        return response.json()
    })
    .then(user => {
        document.getElementById('username').textContent = user.username
        const welcomeName = document.getElementById('welcome-name')
        if (welcomeName) welcomeName.textContent = `${user.username}!`
    })
    .catch(() => {
        document.getElementById('username').textContent = 'Account unavailable'
    })

document.getElementById('logout-btn').addEventListener('click', async () => {
    const response = await fetch('/api/auth/logout', {
        method: 'POST',
        headers: {'X-CSRFToken': window.csrfToken}
    })
    if (response.ok) window.location.href = '/login'
})
