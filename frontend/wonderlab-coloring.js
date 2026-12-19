"use strict";
const $ = id => document.getElementById(id);
const input = $("mc-file");
const dialog = $("mc-quiz");
let file = null, previewUrl = null, busy = false;

function status(message, error = false) {
    $("mc-status").textContent = message;
    $("mc-status").classList.toggle("error", error);
}

function createQuiz() {

    const options = [
        "wonderlab-assets/house_quiz/correct.png",
        "wonderlab-assets/house_quiz/wrong.png"
    ];

    let correctIndex = 0;

    if (Math.random() > 0.5) {
        options.reverse();
        correctIndex = 1;
    }

    showQuiz({
        options: options,
        correct_index: correctIndex,
        question: "Which picture shows the usual color of the sun?",
        explanation: "Wonderful! In drawings, the sun is usually colored yellow."
    });

    status("Your color quiz is ready!");
}
function showQuiz(data) {
    const options = $("mc-options");
    options.replaceChildren();
    $("mc-question").textContent = data.question;
    $("mc-feedback").textContent = "Choose a picture!";
    $("mc-feedback").className = "mc-feedback";
    $("mc-next").hidden = true;
    let solved = false;
    data.options.forEach((src, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "mc-option";
        const image = document.createElement("img");
        image.src = src;
        image.alt = "Colored drawing " + (index === 0 ? "A" : "B");
        button.append(image, document.createTextNode(index === 0 ? "Picture A" : "Picture B"));
        button.onclick = () => {
            if (solved) return;
            if (index === data.correct_index) {
                solved = true;
                button.classList.add("correct");
                Array.from(options.children).forEach(item => item.disabled = true);
                $("mc-feedback").textContent = "⭐ Wonderful! " + data.explanation;
                $("mc-feedback").className = "mc-feedback good";
                $("mc-next").hidden = false;
            } else {
                button.classList.add("wrong");
                $("mc-feedback").textContent = "Good try, little artist! Look at the colors and try the other picture.";
                $("mc-feedback").className = "mc-feedback retry";
            }
        };
        options.append(button);
    });
    if (!dialog.open) dialog.showModal();
}

input.addEventListener("change", () => {
    const selected = input.files[0];
    if (!selected || busy) return;
    file = selected;
    input.value = "";
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    $("mc-preview").src = previewUrl;
    $("mc-preview").hidden = false;
    $("mc-empty").hidden = true;
    if (file.size > 10 * 1024 * 1024) {
        status("Please choose a picture smaller than 10 MB.", true);
        return;
    }
    createQuiz();
});
$("mc-retry").onclick = createQuiz;
$("mc-close").onclick = () => dialog.close();
$("mc-next").onclick = () => {
    dialog.close();
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null; file = null;
    $("mc-preview").removeAttribute("src");
    $("mc-preview").hidden = true;
    $("mc-empty").hidden = false;
    status("");
    input.click();
};
