const SVG_NS = "http://www.w3.org/2000/svg";

const svg = document.getElementById("drawing");
const jsonInput = document.getElementById("json-input");
const status = document.getElementById("status");

const drawingTitle = document.getElementById("drawing-title");
const drawingInfo = document.getElementById("drawing-info");
const promptInput = document.getElementById("prompt-input");
let currentDrawing = null;
const generateButton =
    document.getElementById("generate-btn");

const toolTrace =
    document.getElementById("tool-trace");

function createSVGElement(tag, attributes = {}) {
    const element = document.createElementNS(SVG_NS, tag);

    for (const [key, value] of Object.entries(attributes)) {
        element.setAttribute(key, String(value));
    }

    return element;
}


function drawText(x, y, content, fontSize, centered = false) {
    const text = createSVGElement("text", {
        x,
        y,
        fill: "#e2e8f0",
        "font-size": fontSize,
        "text-anchor": centered ? "middle" : "start",
        "dominant-baseline": "middle"
    });

    text.textContent = content;

    svg.appendChild(text);
}


function renderEntity(entity, fontSize, entities = []) {
    const style = {
        stroke: "#60a5fa",
        "stroke-width": 2,
        "vector-effect": "non-scaling-stroke",
        fill: "none"
    };

    switch (entity.type) {

        case "rectangle": {
            const rect = createSVGElement("rect", {
                ...style,
                x: entity.x,
                y: entity.y,
                width: entity.width,
                height: entity.height,
                fill: "#60a5fa",
                "fill-opacity": 0.06
            });

            svg.appendChild(rect);

            if (entity.label) {

    const containsRectangle = entities.some(other =>

        other !== entity &&

        other.type === "rectangle" &&

        other.x >= entity.x &&
        other.y >= entity.y &&

        other.x + other.width <=
            entity.x + entity.width &&

        other.y + other.height <=
            entity.y + entity.height &&

        (
            other.width < entity.width ||
            other.height < entity.height
        )
    );

    const labelX = entity.x + entity.width / 2;

    const labelY = containsRectangle
        ? entity.y + fontSize * 1.5
        : entity.y + entity.height / 2;

    drawText(
        labelX,
        labelY,
        entity.label,
        fontSize,
        true
    );
}

            break;
        }

        case "line": {
            const line = createSVGElement("line", {
                ...style,
                x1: entity.x1,
                y1: entity.y1,
                x2: entity.x2,
                y2: entity.y2
            });

            svg.appendChild(line);

            break;
        }

        case "circle": {
            const circle = createSVGElement("circle", {
                ...style,
                cx: entity.cx,
                cy: entity.cy,
                r: entity.radius
            });

            svg.appendChild(circle);

            break;
        }

        case "text": {
            drawText(
                entity.x,
                entity.y,
                entity.content,
                fontSize
            );

            break;
        }

        default:
            throw new Error(
                `Unsupported entity: ${entity.type}`
            );
    }
}


function calculateBounds(entities) {

    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;

    function includePoint(x, y) {
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x);
        maxY = Math.max(maxY, y);
    }

    for (const entity of entities) {

        switch (entity.type) {

            case "rectangle":
                includePoint(entity.x, entity.y);
                includePoint(
                    entity.x + entity.width,
                    entity.y + entity.height
                );
                break;

            case "line":
                includePoint(entity.x1, entity.y1);
                includePoint(entity.x2, entity.y2);
                break;

            case "circle":
                includePoint(
                    entity.cx - entity.radius,
                    entity.cy - entity.radius
                );

                includePoint(
                    entity.cx + entity.radius,
                    entity.cy + entity.radius
                );
                break;

            case "text":
                includePoint(entity.x, entity.y);
                break;
        }
    }

    const width = Math.max(maxX - minX, 1);
    const height = Math.max(maxY - minY, 1);

    const padding = Math.max(width, height) * 0.1;

    return {
        x: minX - padding,
        y: minY - padding,
        width: width + 2 * padding,
        height: height + 2 * padding
    };
}

function isRedundantLabel(entity, entities) {

    if (entity.type !== "text") {
        return false;
    }

    const normalize = text =>
        text.trim().toLowerCase().replace(/\s+/g, " ");

    return entities.some(room =>

        room.type === "rectangle" &&

        room.label &&

        normalize(room.label) ===
        normalize(entity.content) &&

        entity.x >= room.x &&

        entity.x <= room.x + room.width &&

        entity.y >= room.y &&

        entity.y <= room.y + room.height
    );
}

function renderDrawing(drawing) {

    svg.replaceChildren();

    const bounds = calculateBounds(drawing.entities);

    const fontSize = Math.max(
        bounds.width,
        bounds.height
    ) * 0.025;

    for (const entity of drawing.entities) {

        if (isRedundantLabel(entity, drawing.entities)) {
            continue;
        }

        renderEntity(entity, fontSize, drawing.entities);
    }

    // Include actual rendered text and geometry.
    const box = svg.getBBox();

    const width = Math.max(box.width, 1);
    const height = Math.max(box.height, 1);
    const padding = Math.max(width, height) * 0.1;

    svg.setAttribute(
        "viewBox",
        `${box.x - padding} ${box.y - padding} ` +
        `${width + 2 * padding} ${height + 2 * padding}`
    );

    drawingTitle.textContent = drawing.title;

    drawingInfo.textContent =
        `${drawing.entities.length} entities | ${drawing.unit}`;

    setStatus("Drawing rendered successfully.");
    try {
    localStorage.setItem(
        "cadsketch-drawing",
        JSON.stringify(drawing)
    );
    } catch {
        // Rendering still works if storage is unavailable.
    }
    currentDrawing = drawing;
}

function downloadFile(content, filename, mimeType) {

    const blob = new Blob(
        [content],
        { type: mimeType }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = filename;

    document.body.appendChild(link);
    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
}


function exportJSON() {

    if (!currentDrawing) {
        setStatus("No drawing available.", true);
        return;
    }

    downloadFile(
        JSON.stringify(currentDrawing, null, 2),
        "cadsketch-drawing.json",
        "application/json"
    );
}


function exportSVG() {

    if (!currentDrawing) {
        setStatus("No drawing available.", true);
        return;
    }

    const exportedSVG = svg.cloneNode(true);

    exportedSVG.setAttribute("width", "1200");
    exportedSVG.setAttribute("height", "800");

    const background = createSVGElement("rect", {
        x: svg.viewBox.baseVal.x,
        y: svg.viewBox.baseVal.y,
        width: svg.viewBox.baseVal.width,
        height: svg.viewBox.baseVal.height,
        fill: "#0b1220"
    });

    exportedSVG.prepend(background);

    const serializer = new XMLSerializer();

    const content = serializer.serializeToString(
        exportedSVG
    );

    downloadFile(
        content,
        "cadsketch-drawing.svg",
        "image/svg+xml"
    );
}


document.getElementById("export-svg")
    .addEventListener("click", exportSVG);

document.getElementById("export-json")
    .addEventListener("click", exportJSON);


function setStatus(message, isError = false) {

    status.textContent = message;
    status.classList.toggle("error", isError);
}


async function renderFromInput() {

    try {
        toolTrace.textContent = "No AI tools executed for this drawing.";
        const drawing = JSON.parse(jsonInput.value);

        const response = await fetch("/api/validate", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(drawing)
        });

        const result = await response.json();

        if (!response.ok) {

            const message = Array.isArray(result.detail)
                ? result.detail.map(error =>
                    `${error.loc.join(".")}: ${error.msg}`
                  ).join("; ")
                : "Drawing validation failed.";

            throw new Error(message);
        }

        renderDrawing(result);

    } catch (error) {
        setStatus(error.message, true);
    }
}


async function loadSample() {

    try {
        toolTrace.textContent = "No AI tools executed for this drawing.";
        const response = await fetch("/api/sample");

        if (!response.ok) {
            throw new Error("Unable to load sample.");
        }

        const sample = await response.json();

        jsonInput.value = JSON.stringify(sample, null, 2);

        renderDrawing(sample);

    } catch (error) {
        setStatus(error.message, true);
    }
}


document.getElementById("render-btn")
    .addEventListener("click", renderFromInput);

document.getElementById("sample-btn")
    .addEventListener("click", loadSample);

async function initialize() {
    try {
        const saved = localStorage.getItem(
            "cadsketch-drawing"
        );

        if (saved) {
            jsonInput.value = saved;
            await renderFromInput();
            return;
        }
    } catch {
        // Fall back to sample drawing.
    }

    await loadSample();
}

initialize();

async function generateFromPrompt() {

    const prompt = promptInput.value.trim();

    if (!prompt) {
        setStatus("Please enter a drawing prompt.", true);
        return;
    }

    generateButton.disabled = true;
    generateButton.textContent = "Generating...";

    toolTrace.textContent = "Waiting for tool output...";

    setStatus("Planning drawing and executing tools...");

    try {

        const response = await fetch("/api/generate", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({ prompt })
        });

        const result = await response.json();

        if (!response.ok) {

            const message =
                typeof result.detail === "string"
                    ? result.detail
                    : "Generation failed.";

            throw new Error(message);
        }

        jsonInput.value = JSON.stringify(
            result.drawing,
            null,
            2
        );

        renderDrawing(result.drawing);

        toolTrace.textContent = JSON.stringify(
            result.trace,
            null,
            2
        );

    } catch (error) {

        toolTrace.textContent = "No successful generation.";

        setStatus(error.message, true);

    } finally {

        generateButton.disabled = false;
        generateButton.textContent = "Generate Drawing";
    }
}


generateButton.addEventListener(
    "click",
    generateFromPrompt
);