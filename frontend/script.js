const API_BASE = "";   // since Flask serves frontend

function uploadForm() {

    const fileInput = document.getElementById("formFile");

    if (!fileInput.files.length) {
        alert("Please select a form image first.");
        return;
    }

    const file = fileInput.files[0];

    // 🔹 Image Preview
    const reader = new FileReader();
    reader.onload = function(e) {
        const img = document.getElementById("previewImage");
        if (img) {
            img.src = e.target.result;
        }
    };
    reader.readAsDataURL(file);

    const formData = new FormData();
    formData.append("file", file);

    fetch("/extract-fields", {
        method: "POST",
        body: formData
    })
    .then(res => {
        if (!res.ok) {
            throw new Error("Server error: " + res.status);
        }
        return res.json();
    })
    .then(data => {

        console.log("OCR Response:", data);

        const container = document.getElementById("dynamicForm");
        container.innerHTML = "";

        if (!data.fields || data.fields.length === 0) {
            container.innerHTML = "<p class='text-danger'>No fields detected.</p>";
            return;
        }

        data.fields.forEach(field => {

            const div = document.createElement("div");
            div.className = "mb-3";

            const label = document.createElement("label");
            label.className = "form-label";

            // 🔥 Safe label handling
            const cleanLabel = field.label || "Field";

            label.innerText = cleanLabel +
                (field.confidence ? ` (Confidence: ${field.confidence}%)` : "");

            const input = document.createElement("input");
            input.type = "text";
            input.className = "form-control";

            // 🔥 Safe autofill
            input.value = field.value || "";

            // 🔥 IMPORTANT: use backend name if available
            input.name = field.name || cleanLabel.toLowerCase();

            div.appendChild(label);
            div.appendChild(input);

            container.appendChild(div);
        });

        // 🔥 Draw bounding boxes (only if function exists)
        if (typeof drawBoxes === "function") {
            setTimeout(() => drawBoxes(data.fields), 300);
        }

    })
    .catch(err => {
        console.error("FULL ERROR:", err);
        alert("Extraction Failed: " + err.message);
    });
}
