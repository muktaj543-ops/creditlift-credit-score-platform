
// ======================================
// HELPER FUNCTION
// ======================================

async function apiRequest(url, method = "GET", data = null) {
    const options = {
        method: method,
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "Something went wrong.");
    }

    return result;
}


// ======================================
// LOGIN
// ======================================

document.getElementById("loginForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;
    const message = document.getElementById("loginMessage");

    message.textContent = "Logging in...";

    try {
        await apiRequest("/api/login", "POST", {
            email: email,
            password: password
        });

        message.textContent = "Login successful! Opening dashboard...";

        window.location.href = "/dashboard";

    } catch (error) {
        message.textContent = error.message;
    }
});


// ======================================
// REGISTRATION
// ======================================

document.getElementById("registerForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const name = document.getElementById("registerName").value.trim();
    const email = document.getElementById("registerEmail").value.trim();
    const password = document.getElementById("registerPassword").value;

    const message = document.getElementById("registerMessage");

    message.textContent = "Creating account...";

    try {
        await apiRequest("/api/register", "POST", {
            name: name,
            email: email,
            password: password
        });

        message.textContent = "Account created! Opening dashboard...";

        window.location.href = "/dashboard";

    } catch (error) {
        message.textContent = error.message;
    }
});
