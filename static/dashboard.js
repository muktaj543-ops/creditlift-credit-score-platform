
// ======================================
// API HELPER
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
        if (response.status === 401) {
            window.location.href = "/";
        }
        throw new Error(result.error || "Something went wrong.");
    }

    return result;
}


// ======================================
// DASHBOARD SUMMARY
// ======================================

async function loadDashboard() {
    try {
        const data = await apiRequest("/api/dashboard");

        document.getElementById("totalAnalyses").textContent =
            data.total_analyses;

        document.getElementById("totalPayments").textContent =
            data.total_payments;

        document.getElementById("pendingPayments").textContent =
            data.pending_payments;

        document.getElementById("paidPayments").textContent =
            data.paid_payments;

    } catch (error) {
        console.error(error.message);
    }
}


// ======================================
// WHAT-IF SIMULATOR AND SCORE CHART
// ======================================

let lastAnalysis, scoreChart, latestRequest = 0;

const slider = document.getElementById("usageSlider");

slider.addEventListener("input", async function() {
    const requestId = ++latestRequest;
    document.getElementById("usageValue").value = slider.value;

    const data = await apiRequest("/api/simulate", "POST", {
        ...lastAnalysis.inputs,
        utilization: Number(slider.value)
    });

    if (requestId !== latestRequest) return;

    const change = data.score - lastAnalysis.score;
    document.getElementById("whatIfResult").textContent =
        "Estimated score: " + data.score + " (" + (change >= 0 ? "+" : "") + change + " points)";
});

function drawChart(records) {
    if (!window.Chart) return;
    if (scoreChart) scoreChart.destroy();

    const oldestFirst = [...records].reverse();

    scoreChart = new Chart(document.getElementById("scoreChart"), {
        type: "line",
        data: {
            labels: oldestFirst.map((r, i) => "Check " + (i + 1)),
            datasets: [{ label: "Estimated score", data: oldestFirst.map(r => r.score) }]
        },
        options: { scales: { y: { min: 300, max: 900 } } }
    });
}


// ======================================
// CREDIT ANALYZER
// ======================================

document.getElementById("creditForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const creditLimit = Number(document.getElementById("creditLimit").value);
    const outstanding = Number(document.getElementById("outstanding").value);
    const missedPayments = Number(document.getElementById("missedPayments").value);
    const enquiries = Number(document.getElementById("enquiries").value);

    const resultBox = document.getElementById("analysisResult");

    if (
        !Number.isFinite(creditLimit) ||
        !Number.isFinite(outstanding) ||
        !Number.isInteger(missedPayments) ||
        !Number.isInteger(enquiries) ||
        creditLimit <= 0 ||
        outstanding < 0 ||
        outstanding > creditLimit ||
        missedPayments < 0 ||
        enquiries < 0
    ) {
        resultBox.textContent = "Please enter valid credit details.";
        return;
    }

    resultBox.textContent = "Analyzing your credit details...";

    try {
        const data = await apiRequest("/api/analyze", "POST", {
            creditLimit,
            outstanding,
            missedPayments,
            enquiries
        });

        resultBox.replaceChildren();

        const heading = document.createElement("h3");
        heading.textContent = "Credit Analysis Result";

        const score = document.createElement("h2");
        score.textContent = "Estimated Score: " + data.score + " / 900";

        lastAnalysis = {
            score: data.score,
            inputs: { missedPayments, enquiries }
        };
        slider.value = data.utilization;
        document.getElementById("usageValue").value = slider.value;
        document.getElementById("whatIfResult").textContent = "Move the slider to see the effect.";
        document.getElementById("whatIf").hidden = false;

        const utilization = document.createElement("p");
        utilization.textContent =
            "Credit Utilization: " + data.utilization + "%";

        const category = document.createElement("p");
        category.textContent =
            "Utilization Category: " + data.category;

        const recommendationHeading = document.createElement("h4");
        recommendationHeading.textContent = "Recommendations";

        const list = document.createElement("ul");

        data.recommendations.forEach(function(item) {
            const li = document.createElement("li");
            li.textContent = item;
            list.appendChild(li);
        });

        const disclaimer = document.createElement("p");
        disclaimer.textContent =
            "Note: This is an educational assessment, not an official credit score.";

        resultBox.append(
            heading,
            score,
            utilization,
            category,
            recommendationHeading,
            list,
            disclaimer
        );

        await loadDashboard();
        await loadHistory();

    } catch (error) {
        resultBox.textContent = error.message;
    }
});


// ======================================
// ADD PAYMENT
// ======================================

document.getElementById("paymentForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const paymentName = document.getElementById("paymentName").value.trim();
    const paymentAmount = Number(document.getElementById("paymentAmount").value);
    const dueDate = document.getElementById("dueDate").value;
    const paymentStatus = document.getElementById("paymentStatus").value;

    const message = document.getElementById("paymentMessage");

    if (!paymentName || !Number.isFinite(paymentAmount) || paymentAmount <= 0 || !dueDate) {
        message.textContent = "Please enter valid payment details.";
        return;
    }

    message.textContent = "Adding payment...";

    try {
        const data = await apiRequest("/api/payments", "POST", {
            payment_name: paymentName,
            amount: paymentAmount,
            due_date: dueDate,
            status: paymentStatus
        });

        message.textContent = data.message;

        document.getElementById("paymentForm").reset();

        await loadPayments();
        await loadDashboard();

    } catch (error) {
        message.textContent = error.message;
    }
});


// ======================================
// LOAD PAYMENTS
// ======================================

async function loadPayments() {
    const paymentList = document.getElementById("paymentList");

    try {
        const payments = await apiRequest("/api/payments");

        paymentList.replaceChildren();

        if (payments.length === 0) {
            paymentList.textContent = "No payments added yet.";
            return;
        }

        payments.forEach(function(payment) {

            const card = document.createElement("div");
            card.className = "feature-card";
            card.style.marginBottom = "15px";

            const title = document.createElement("h3");
            title.textContent = payment.payment_name;

            const amount = document.createElement("p");
            amount.textContent = "Amount: ₹" + Number(payment.amount).toFixed(2);

            const date = document.createElement("p");
            date.textContent = "Due Date: " + payment.due_date;

            const status = document.createElement("p");
            status.textContent = "Status: " + payment.status;

            const today = new Date().toLocaleDateString("en-CA");
            if (payment.status === "Pending" && payment.due_date < today) {
                status.textContent = "Status: Overdue";
                status.style.color = "#c0392b";
                status.style.fontWeight = "bold";
            }

            const updateButton = document.createElement("button");
            updateButton.className = "primary-button";
            updateButton.style.margin = "8px";
            updateButton.textContent =
                payment.status === "Paid" ? "Mark Pending" : "Mark Paid";

            updateButton.addEventListener("click", async function() {
                const newStatus =
                    payment.status === "Paid" ? "Pending" : "Paid";

                try {
                    await apiRequest(
                        "/api/payments/" + payment.id,
                        "PUT",
                        { status: newStatus }
                    );

                    await loadPayments();
                    await loadDashboard();

                } catch (error) {
                    alert(error.message);
                }
            });

            const deleteButton = document.createElement("button");
            deleteButton.className = "primary-button";
            deleteButton.style.background = "#c0392b";
            deleteButton.style.margin = "8px";
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", async function() {
                if (!confirm("Are you sure you want to delete this payment?")) {
                    return;
                }

                try {
                    await apiRequest(
                        "/api/payments/" + payment.id,
                        "DELETE"
                    );

                    await loadPayments();
                    await loadDashboard();

                } catch (error) {
                    alert(error.message);
                }
            });

            card.append(
                title,
                amount,
                date,
                status,
                updateButton,
                deleteButton
            );

            paymentList.appendChild(card);
        });

    } catch (error) {
        paymentList.textContent = error.message;
    }
}


// ======================================
// CREDIT ANALYSIS HISTORY
// ======================================

async function loadHistory() {
    const historyResult = document.getElementById("historyResult");

    try {
        const records = await apiRequest("/api/history");

        historyResult.replaceChildren();
        drawChart(records);

        if (records.length === 0) {
            historyResult.textContent = "No credit analysis history available.";
            return;
        }

        records.forEach(function(record) {

            const card = document.createElement("div");
            card.className = "feature-card";
            card.style.marginBottom = "15px";

            const utilization = document.createElement("p");
            utilization.textContent =
                "Credit Utilization: " + record.utilization.toFixed(2) + "%";

            const category = document.createElement("p");
            category.textContent =
                "Category: " + record.category;

            const missed = document.createElement("p");
            missed.textContent =
                "Missed Payments: " + record.missed_payments;

            const enquiries = document.createElement("p");
            enquiries.textContent =
                "Credit Enquiries: " + record.enquiries;

            const date = document.createElement("p");
            date.textContent =
                "Date: " + record.created_at;

            const scoreLine = document.createElement("p");
            scoreLine.textContent = "Estimated Score: " + record.score;

            card.append(
                scoreLine,
                utilization,
                category,
                missed,
                enquiries,
                date
            );

            historyResult.appendChild(card);
        });

    } catch (error) {
        historyResult.textContent = error.message;
    }
}


// ======================================
// LOGOUT
// ======================================

document.getElementById("logoutButton").addEventListener("click", async function() {

    try {
        await apiRequest("/api/logout", "POST");
        window.location.href = "/";

    } catch (error) {
        alert(error.message);
    }
});


// ======================================
// LOAD DATA WHEN DASHBOARD OPENS
// ======================================

loadDashboard();
loadPayments();
loadHistory();
