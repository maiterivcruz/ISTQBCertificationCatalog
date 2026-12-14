/* Capture original DOM order on page load for reset restore */
const originalOrder = [...document.querySelectorAll('.question-card')];
const statusFilters = [...document.querySelectorAll('.status-filter input')];
const filterMessage = document.getElementById('filter-message');

let submitted = false;
let submissionController = null;

let timerSecondsLeft = 0;
let timerInterval = null;
const timerBadge = document.getElementById('timer-badge');

function formatTime(totalSeconds) {
    const h = Math.floor(totalSeconds / 3600);
    const m = Math.floor((totalSeconds % 3600) / 60);
    const s = totalSeconds % 60;
    const mmss = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
    return h > 0 ? `${h}:${mmss}` : mmss;
}

function updateTimerDisplay() {
    document.getElementById('timer-count').textContent = formatTime(timerSecondsLeft);
}

function startTimer() {
    stopTimer();
    timerInterval = setInterval(() => {
        timerSecondsLeft--;
        updateTimerDisplay();
        if (timerSecondsLeft <= 0) {
            stopTimer();
            submitExam();
        }
    }, 1000);
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

/* Back to the pre-exam state: no countdown until a duration is chosen */
function resetTimer() {
    stopTimer();
    timerSecondsLeft = 0;
    document.getElementById('timer-count').textContent = '--:--';
    timerBadge.classList.add('timer-idle');
}

function startExamTimer(minutes) {
    timerSecondsLeft = minutes * 60;
    timerBadge.classList.remove('timer-idle');
    updateTimerDisplay();
    startTimer();
}

document.querySelectorAll('.timer-btn').forEach(btn => {
    btn.addEventListener('click', () => startExamTimer(Number(btn.dataset.minutes)));
});

function filterQuestions() {
    const selected = new Set(statusFilters.filter(input => input.checked).map(input => input.value));
    originalOrder.forEach(card => {
        card.hidden = !selected.has(card.dataset.filterStatus);
    });
    filterMessage.hidden = selected.size > 0;
    filterMessage.textContent = selected.size ? '' : 'No status selected.';
}

statusFilters.forEach(input => input.addEventListener('change', filterQuestions));

async function submitExam() {
    if (submitted || submissionController) return;
    const controller = new AbortController();
    submissionController = controller;
    const timerWasRunning = timerInterval !== null;
    stopTimer();
    document.getElementById('submit-btn').disabled = true;
    const message = document.getElementById('submit-message');
    message.hidden = true;
    const answers = {};

    originalOrder.forEach(card => {
        const id = card.id.replace('card-', '');
        answers[id] = [];
        card.querySelectorAll('input').forEach(input => {
            if (input.checked) answers[id].push(input.value);
            input.disabled = true;
        });
    });
    document.querySelectorAll('.timer-btn').forEach(btn => btn.disabled = true);

    try {
        const response = await fetch(document.body.dataset.submitUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': document.querySelector('[name="csrfmiddlewaretoken"]').value,
            },
            body: JSON.stringify({answers}),
            signal: controller.signal,
        });
        if (!response.ok) {
            throw new Error(`Server returned ${response.status}`);
        }
        const result = await response.json();
        if (submissionController !== controller) return;
        const statusGroups = {correct: 'correct', passed: 'correct', wrong: 'wrong', pending: 'pending', ungraded: 'pending'};
        const cardsById = new Map(originalOrder.map(card => [card.id.replace('card-', ''), card]));
        if (!Array.isArray(result.questions) || result.questions.length !== cardsById.size ||
            result.questions.some(question => !cardsById.has(String(question.id)) ||
                !Object.hasOwn(statusGroups, question.status)) ||
            new Set(result.questions.map(question => String(question.id))).size !== cardsById.size) {
            throw new Error('Invalid question statuses in submission response');
        }

        result.questions.forEach(question => {
            const id = question.id;
            cardsById.get(String(id)).dataset.filterStatus = statusGroups[question.status];
            answers[id].forEach(val => {
                const label = document.getElementById(`lbl-${id}-${val}`);
                if (question.status === 'correct' || question.status === 'passed' || question.status === 'wrong') {
                    label.classList.add(question.status === 'wrong' ? 'wrong' : 'correct');
                }
            });
            if (question.status !== 'correct' && question.status !== 'passed') {
                question.correct_options.forEach(val => {
                    const label = document.getElementById(`lbl-${id}-${val}`);
                    if (label) label.classList.add('correct');
                });
            }
            const panel = document.getElementById(`answer-${id}`);
            panel.querySelector('.answer-content').innerHTML = question.explanation_html;
            panel.querySelector('.answer-ungraded').hidden = question.correct_options.length > 0;
            panel.classList.add('visible');
        });

        document.getElementById('right-count').textContent = result.correct;
        document.getElementById('wrong-count').textContent = result.wrong;
        document.getElementById('pending-count').textContent = result.pending;
        if (result.ungraded) {
            message.textContent = `${result.ungraded} answered question(s) could not be graded because the answer key is unavailable. They are included in the Pending filter but not the Pending count.`;
            message.hidden = false;
        }
        const statusEl = document.getElementById('status-text');
        statusEl.classList.remove('status-pending', 'status-passed', 'status-failed');
        statusEl.textContent = result.status;
        statusEl.classList.add(result.status === 'Passed' ? 'status-passed' : 'status-failed');
        submitted = true;
        statusFilters.forEach(input => {
            input.checked = true;
            input.disabled = false;
        });
        filterQuestions();
    } catch (error) {
        if (submissionController !== controller) return;
        message.textContent = `Unable to submit the exam (${error.message}). Please try again.`;
        message.hidden = false;
        document.getElementById('submit-btn').disabled = false;
        originalOrder.forEach(card => card.querySelectorAll('input').forEach(input => input.disabled = false));
        document.querySelectorAll('.timer-btn').forEach(btn => btn.disabled = false);
        if (timerWasRunning && timerSecondsLeft > 0) startTimer();
    } finally {
        if (submissionController === controller) submissionController = null;
    }
}

/* Restore original DOM order and reset all question state */
function resetAll() {
    if (submissionController) {
        submissionController.abort();
        submissionController = null;
    }
    submitted = false;
    document.getElementById('submit-btn').disabled = false;
    document.querySelectorAll('.timer-btn').forEach(btn => btn.disabled = false);
    document.getElementById('submit-message').hidden = true;
    document.getElementById('right-count').textContent = '0';
    document.getElementById('wrong-count').textContent = '0';
    document.getElementById('pending-count').textContent = '0';
    statusFilters.forEach(input => {
        input.checked = true;
        input.disabled = true;
    });
    filterMessage.hidden = true;
    filterMessage.textContent = '';
    resetTimer();

    const statusEl = document.getElementById('status-text');
    statusEl.textContent = 'Pending';
    statusEl.classList.remove('status-passed', 'status-failed');
    statusEl.classList.add('status-pending');

    const container = document.querySelector('main');
    const empty = container.querySelector('.empty');

    originalOrder.forEach(card => container.appendChild(card));
    if (empty) container.appendChild(empty);

    document.querySelectorAll('.question-card').forEach((card, i) => {
        const id = card.id.replace('card-', '');
        card.hidden = false;
        delete card.dataset.filterStatus;
        card.querySelector('.q-number').textContent = i + 1;

        card.querySelectorAll('input[type="radio"], input[type="checkbox"]').forEach(r => {
            r.checked = false;
            r.disabled = false;
        });

        card.querySelectorAll('.option-label').forEach(lbl => {
            lbl.classList.remove('correct', 'wrong');
        });

        const panel = document.getElementById(`answer-${id}`);
        panel.classList.remove('visible');
        panel.querySelector('.answer-content').textContent = '';
        panel.querySelector('.answer-ungraded').hidden = true;
    });
}

function shuffleQuestions() {
    if (submitted || submissionController) resetAll();

    const container = document.querySelector('main');
    const cards = [...container.querySelectorAll('.question-card')];

    /* Fisher-Yates in-place shuffle */
    for (let i = cards.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        container.insertBefore(cards[j], cards[i].nextSibling);
        [cards[i], cards[j]] = [cards[j], cards[i]];
    }

    container.querySelectorAll('.question-card').forEach((card, i) => {
        card.querySelector('.q-number').textContent = i + 1;
    });
}

/* Sidebar mobile drawer/dropdown toggle */
const sidebarToggleBtn = document.getElementById('sidebar-toggle-btn');
const examSidebar = document.getElementById('exam-sidebar');

if (sidebarToggleBtn && examSidebar) {
    sidebarToggleBtn.addEventListener('click', () => {
        const isOpen = examSidebar.classList.toggle('open');
        sidebarToggleBtn.classList.toggle('open', isOpen);
        sidebarToggleBtn.setAttribute('aria-expanded', String(isOpen));
    });
}
