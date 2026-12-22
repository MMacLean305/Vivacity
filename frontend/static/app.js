document.getElementById('logout-btn').addEventListener('click', async () => {
    const response = await fetch('/api/auth/logout', {
        method: 'POST',
        headers: window.Vivacity.csrfHeaders()
    })
    if (response.ok) window.location.href = '/login'
})
