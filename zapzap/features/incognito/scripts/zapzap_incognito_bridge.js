/* Native ZapZap QWebChannel & DOM bridge for WAIncognito */

(() => {
    if (window.__zapzapIncognitoBridgeInitialized) {
        return;
    }
    window.__zapzapIncognitoBridgeInitialized = true;

    let currentOptions = Object.assign(
        {
            enabled: true,
            readConfirmationsHook: true,
            onlineUpdatesHook: false,
            typingUpdatesHook: false,
            saveDeletedMsgs: true,
            showDeviceTypes: true,
            autoReceiptOnReplay: true,
            safetyDelay: 0,
            allowStatusDownload: true,
            showReadWarning: true,
        },
        window.__zapzapIncognitoInitialOptions || {}
    );

    let interceptionWorking = Boolean(window.__zapzapIncognitoWorking);
    let bridge = window._zapZapBridge || null;
    var pseudoMsgsIDs = window.pseudoMsgsIDs || new Set();
    window.pseudoMsgsIDs = pseudoMsgsIDs;
    window.__zapzapShowReadWarning = Boolean(currentOptions.showReadWarning);

    function getBridge() {
        if (bridge) {
            return bridge;
        }
        if (window._zapZapBridge) {
            bridge = window._zapZapBridge;
            return bridge;
        }
        return null;
    }

    function notifyBridgeStatus(working) {
        const activeBridge = getBridge();
        if (activeBridge && typeof activeBridge.on_incognito_status_changed === "function") {
            try {
                activeBridge.on_incognito_status_changed(Boolean(working));
            } catch (err) {
                console.warn("ZapZap Incognito: failed to report status", err);
            }
        }
    }

    function notifyBridgeDeletedMessage(detailJson) {
        const activeBridge = getBridge();
        if (activeBridge && typeof activeBridge.on_incognito_deleted_message === "function") {
            try {
                activeBridge.on_incognito_deleted_message(detailJson);
            } catch (err) {
                console.warn("ZapZap Incognito: failed to forward deleted message", err);
            }
        }
    }

    function notifyBridgeOptionChanged(key, value) {
        const activeBridge = getBridge();
        if (activeBridge && typeof activeBridge.on_incognito_option_changed === "function") {
            try {
                activeBridge.on_incognito_option_changed(key, JSON.stringify(value));
            } catch (err) {
                console.warn("ZapZap Incognito: failed to persist option", err);
            }
        }
    }

    function dispatchOptionsUpdate(options) {
        const prevOnline = Boolean(currentOptions.onlineUpdatesHook);
        currentOptions = Object.assign({}, currentOptions, options || {});
        if ("showReadWarning" in currentOptions) {
            window.__zapzapShowReadWarning = Boolean(currentOptions.showReadWarning);
        }

        const nextOnline = Boolean(currentOptions.onlineUpdatesHook);
        if (nextOnline !== prevOnline) {
            document.dispatchEvent(
                new CustomEvent(nextOnline ? "onPresenceOptionTicked" : "onPresenceOptionUnticked")
            );
        }

        document.dispatchEvent(
            new CustomEvent("onOptionsUpdate", {
                detail: JSON.stringify(currentOptions),
            })
        );
    }

    window.__zapzapIncognito = {
        updateOptions(options) {
            dispatchOptionsUpdate(options);
        },
        getOptions() {
            return Object.assign({}, currentOptions);
        },
        isWorking() {
            return interceptionWorking;
        },
    };

    document.addEventListener("zapzapBridgeReady", function (e) {
        if (e && e.detail) {
            bridge = e.detail;
            if (interceptionWorking) {
                notifyBridgeStatus(true);
            }
        }
    });

    // If theme_controller hasn't attached window._zapZapBridge yet, poll briefly.
    let bridgePollAttempts = 0;
    const bridgePollTimer = setInterval(() => {
        bridgePollAttempts++;
        if (window._zapZapBridge) {
            bridge = window._zapZapBridge;
            clearInterval(bridgePollTimer);
            if (interceptionWorking) {
                notifyBridgeStatus(true);
            }
        } else if (bridgePollAttempts > 120) {
            clearInterval(bridgePollTimer);
        }
    }, 250);

    document.addEventListener("onInterceptionWorking", function (e) {
        try {
            const detail = e && e.detail ? JSON.parse(e.detail) : {};
            interceptionWorking = Boolean(detail.isInterceptionWorking);
        } catch (_) {
            interceptionWorking = true;
        }
        notifyBridgeStatus(interceptionWorking);

        if (window.deletedMessagesDB) {
            try {
                const tx = window.deletedMessagesDB.transaction("msgs", "readonly");
                const keys = tx.objectStore("msgs").getAll();
                keys.onsuccess = () => {
                    (keys.result || []).forEach((value) => {
                        if (value && value.originalID) {
                            pseudoMsgsIDs.add(value.originalID);
                        }
                    });
                };
            } catch (err) {
                console.warn("ZapZap Incognito: failed to populate pseudoMsgsIDs", err);
            }
        }
    });

    document.addEventListener("pseudoMsgs", function (e) {
        if (e && e.detail) {
            pseudoMsgsIDs.add(e.detail);
        }
    });

    document.addEventListener("zapzapIncognitoDeletedMessage", function (e) {
        if (e && typeof e.detail === "string") {
            notifyBridgeDeletedMessage(e.detail);
        }
    });

    function showNativeModal({ title, message, checkboxLabel, confirmText, cancelText, onConfirm }) {
        const existing = document.querySelector(".zapzap-incognito-modal-backdrop");
        if (existing) {
            existing.remove();
        }

        const backdrop = document.createElement("div");
        backdrop.className = "zapzap-incognito-modal-backdrop";

        const modal = document.createElement("div");
        modal.className = "zapzap-incognito-modal";

        const h3 = document.createElement("h3");
        h3.textContent = title;
        modal.appendChild(h3);

        const p = document.createElement("p");
        p.textContent = message;
        modal.appendChild(p);

        let checkbox = null;
        if (checkboxLabel) {
            const label = document.createElement("label");
            checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            label.appendChild(checkbox);
            const span = document.createElement("span");
            span.textContent = checkboxLabel;
            label.appendChild(span);
            modal.appendChild(label);
        }

        const actions = document.createElement("div");
        actions.className = "zapzap-incognito-modal-actions";

        if (cancelText) {
            const cancelBtn = document.createElement("button");
            cancelBtn.type = "button";
            cancelBtn.className = "zapzap-incognito-btn-cancel";
            cancelBtn.textContent = cancelText;
            cancelBtn.addEventListener("click", () => backdrop.remove());
            actions.appendChild(cancelBtn);
        }

        const confirmBtn = document.createElement("button");
        confirmBtn.type = "button";
        confirmBtn.className = "zapzap-incognito-btn-confirm";
        confirmBtn.textContent = confirmText || "OK";
        confirmBtn.addEventListener("click", () => {
            const checked = checkbox ? Boolean(checkbox.checked) : false;
            backdrop.remove();
            if (typeof onConfirm === "function") {
                onConfirm(checked);
            }
        });
        actions.appendChild(confirmBtn);

        modal.appendChild(actions);
        backdrop.appendChild(modal);
        backdrop.addEventListener("click", (evt) => {
            if (evt.target === backdrop) {
                backdrop.remove();
            }
        });
        document.body.appendChild(backdrop);
    }

    document.addEventListener("onMarkAsReadClick", function (e) {
        let data = {};
        try {
            data = JSON.parse(e.detail);
        } catch (_) {
            return;
        }
        if (currentOptions.readConfirmationsHook && currentOptions.showReadWarning) {
            showNativeModal({
                title: "Mark chat as read?",
                message: `${data.name || "This chat"} will know you read their messages.`,
                checkboxLabel: "Don't ask me again",
                confirmText: "Mark as read",
                cancelText: "Cancel",
                onConfirm: (dontAskAgain) => {
                    document.dispatchEvent(
                        new CustomEvent("sendReadConfirmation", { detail: JSON.stringify(data) })
                    );
                    if (dontAskAgain) {
                        currentOptions.showReadWarning = false;
                        window.__zapzapShowReadWarning = false;
                        notifyBridgeOptionChanged("showReadWarning", false);
                        document.dispatchEvent(
                            new CustomEvent("onOptionsUpdate", {
                                detail: JSON.stringify({ showReadWarning: false }),
                            })
                        );
                    }
                },
            });
        } else {
            document.dispatchEvent(
                new CustomEvent("sendReadConfirmation", { detail: JSON.stringify(data) })
            );
        }
    });

    function createInlineSvgContainer(svgMarkup, title, size) {
        const wrapper = document.createElement("div");
        if (title) {
            wrapper.setAttribute("title", title);
            wrapper.setAttribute("aria-label", title);
        }
        wrapper.innerHTML = svgMarkup || "";
        const svg = wrapper.querySelector("svg");
        if (svg) {
            svg.setAttribute("width", String(size));
            svg.setAttribute("height", String(size));
        }
        return wrapper;
    }

    function restoreViewOnceMessageIfNeeded(messageNode, msgID) {
        if (!window.indexedDB) return;
        const viewOnceDBOpenRequest = window.indexedDB.open("viewOnce", 2);
        viewOnceDBOpenRequest.onupgradeneeded = function (event) {
            const db = event.target.result;
            if (!db.objectStoreNames.contains("msgs")) {
                const store = db.createObjectStore("msgs", { keyPath: "id" });
                store.createIndex("id_index", "id");
            }
        };
        viewOnceDBOpenRequest.onsuccess = function () {
            try {
                const viewOnceDB = viewOnceDBOpenRequest.result;
                const keys = viewOnceDB.transaction("msgs", "readonly").objectStore("msgs").getAll();
                keys.onsuccess = () => {
                    (keys.result || []).forEach((value) => {
                        if (!value || value.id !== msgID || !value.dataURI) return;
                        let viewOnceExplanation = null;
                        const aElements = messageNode.getElementsByTagName("a");
                        for (let i = 0; i < aElements.length; i++) {
                            if (aElements[i].innerHTML.includes("Learn more")) {
                                viewOnceExplanation = aElements[i].parentElement;
                                break;
                            }
                        }
                        if (!viewOnceExplanation) return;
                        viewOnceExplanation.innerHTML = "";

                        if (value.dataURI.startsWith("data:image")) {
                            const img = document.createElement("img");
                            img.src = value.dataURI;
                            img.style.cssText = "width: 100%;";
                            viewOnceExplanation.appendChild(img);
                        } else if (value.dataURI.startsWith("data:video")) {
                            const video = document.createElement("video");
                            video.controls = true;
                            video.src = value.dataURI;
                            viewOnceExplanation.appendChild(video);
                        } else if (value.dataURI.startsWith("data:audio")) {
                            const audio = document.createElement("audio");
                            audio.controls = true;
                            audio.src = value.dataURI;
                            viewOnceExplanation.appendChild(audio);
                        }

                        if (value.caption != null) {
                            const textSpan = document.createElement("span");
                            textSpan.style.cssText = "font-style: normal; color: rgba(241, 241, 242, 0.95); margin-top: 10px; margin-bottom: 10px;";
                            textSpan.className = "copyable-text selectable-text";
                            textSpan.textContent = value.caption;
                            viewOnceExplanation.appendChild(textSpan);
                        }

                        const learnMore = document.createElement("a");
                        learnMore.className = "incognito-view-once-learn-more";
                        learnMore.href = "#";
                        learnMore.textContent = "Sent as view once: Learn more";
                        learnMore.addEventListener("click", (evt) => {
                            evt.preventDefault();
                            showNativeModal({
                                title: "View-once message",
                                message:
                                    "This message was sent as view-once. The recipient's device still shows it as unopened, and you can view it safely.",
                                confirmText: "Got it",
                            });
                        });
                        viewOnceExplanation.appendChild(learnMore);
                    });
                };
            } catch (err) {
                console.warn("ZapZap Incognito: view-once restore failed", err);
            }
        };
    }

    function tryToSynthesizeMessage(messageSubElement, messageData) {
        messageSubElement.textContent = "";

        const titleSpan = document.createElement("span");
        const textSpan = document.createElement("span");
        textSpan.style.cssText = "font-style: normal; color: rgba(241, 241, 242, 0.95)";
        textSpan.className = "copyable-text selectable-text";
        titleSpan.style.cssText = "font-style: normal; color: rgb(190, 190, 190)";

        if (messageData.isMedia) {
            titleSpan.textContent = "Restored media:\n";
            messageSubElement.appendChild(titleSpan);
            if (messageData.mediaText) {
                textSpan.textContent = "\n" + messageData.mediaText;
            }
            if (messageData.type === "image" || messageData.type === "sticker") {
                const imgTag = document.createElement("img");
                if (messageData.type === "sticker") {
                    imgTag.className = UIClassNames.STICKER_MESSAGE_TAG;
                } else {
                    imgTag.style.cssText = "width: 100%;";
                }
                imgTag.src = "data:" + messageData.mimetype + ";base64," + messageData.body;
                messageSubElement.appendChild(imgTag);
            } else if (messageData.type === "video") {
                const vidTag = document.createElement("video");
                vidTag.controls = true;
                vidTag.style.cssText = "width: 100%;";
                const sourceTag = document.createElement("source");
                sourceTag.type = messageData.mimetype;
                sourceTag.src = "data:" + messageData.mimetype + ";base64," + messageData.body;
                vidTag.appendChild(sourceTag);
                messageSubElement.appendChild(vidTag);
            } else if (messageData.type === "document") {
                const aTag = document.createElement("a");
                aTag.download = messageData.fileName || "document";
                aTag.href = "data:" + messageData.mimetype + ";base64," + messageData.body;
                aTag.textContent = 'Download "' + (messageData.fileName || "document") + '"';
                messageSubElement.appendChild(aTag);
            } else if (messageData.type === "ptt") {
                const audioTag = document.createElement("audio");
                audioTag.controls = true;
                const sourceTag = document.createElement("source");
                sourceTag.type = messageData.mimetype;
                sourceTag.src = "data:" + messageData.mimetype + ";base64," + messageData.body;
                audioTag.appendChild(sourceTag);
                messageSubElement.appendChild(audioTag);
            }
        } else if (messageData.type === "vcard") {
            const parts = String(messageData.body || "").split(":");
            const phone = parts.length >= 2 ? parts[parts.length - 2].slice(0, -4) : "";
            const name = parts.length >= 5 ? parts[4].split(";")[0].slice(0, -4) : "";
            titleSpan.textContent = "Restored contact card:\n";
            textSpan.textContent = `Name: ${name}\nContact No.: `;
            const aTagPhone = document.createElement("a");
            aTagPhone.href = "tel:" + phone;
            aTagPhone.textContent = phone;
            aTagPhone.target = "_blank";
            aTagPhone.rel = "noopener noreferrer";
            messageSubElement.appendChild(titleSpan);
            textSpan.appendChild(aTagPhone);
        } else if (messageData.type === "location") {
            titleSpan.textContent = "Restored location:\n";
            messageSubElement.appendChild(titleSpan);
            const imgTag = document.createElement("img");
            imgTag.style.cssText = "width: 100%;";
            imgTag.src = "data:" + messageData.mimetype + ";base64," + messageData.body;
            messageSubElement.appendChild(imgTag);
            const locationLink = document.createElement("a");
            locationLink.target = "_blank";
            locationLink.rel = "noopener noreferrer";
            locationLink.href =
                "https://www.google.com/maps/search/?api=1&query=" +
                encodeURIComponent(messageData.lat + " " + messageData.lng);
            locationLink.textContent = "Google Maps Link";
            messageSubElement.appendChild(locationLink);
        } else {
            titleSpan.textContent = "Restored message:\n";
            textSpan.textContent = messageData.body || "";
            messageSubElement.appendChild(titleSpan);
        }

        messageSubElement.appendChild(textSpan);
    }

    function restoreDeletedMessageIfNeeded(messageNode, msgID) {
        function onDeletedMessageReceived(e) {
            let data = {};
            try {
                data = JSON.parse(e.detail);
            } catch (_) {
                return;
            }
            if (data.messageID !== msgID) return;
            document.removeEventListener("onDeletedMessageReceived", onDeletedMessageReceived);

            const messageData = data.messageData;
            const didFind = messageData !== undefined && messageData !== null;
            const shouldSynthesize = (messageNode.textContent || "").includes("message was deleted");

            if (!didFind && !shouldSynthesize) {
                return;
            }

            if (didFind) {
                const bubbleElement = messageNode.querySelector(":scope [data-testid] > div");
                if (bubbleElement) {
                    bubbleElement.setAttribute("deleted-message", "true");
                }
                if (!shouldSynthesize) {
                    return;
                }
            }

            const messageSubElement = messageNode.getElementsByClassName(UIClassNames.CHAT_MESSAGE_INNER_TEXT_DIV)[0];
            if (!messageSubElement) return;

            if (!didFind && shouldSynthesize) {
                messageSubElement.textContent = "";
                const textSpan = document.createElement("span");
                textSpan.textContent = "Failed to restore message";
                messageSubElement.appendChild(textSpan);
                if (messageNode.parentNode && messageNode.parentNode.setAttribute) {
                    messageNode.parentNode.setAttribute("deleted-message", "true");
                }
                return;
            }

            tryToSynthesizeMessage(messageSubElement, messageData);
        }

        document.addEventListener("onDeletedMessageReceived", onDeletedMessageReceived);
        document.dispatchEvent(
            new CustomEvent("getDeletedMessageByID", {
                detail: JSON.stringify({ messageID: msgID }),
            })
        );
    }

    function markMessageNodeDeviceIfPossible(messageNode, msgID) {
        if (!currentOptions.showDeviceTypes) return;
        const isOutgoingMessage = messageNode.innerHTML.includes('aria-label="You:"');
        if (isOutgoingMessage) return;

        function onDeviceTypeReceived(e) {
            let data = {};
            try {
                data = JSON.parse(e.detail);
            } catch (_) {
                return;
            }
            if (data.messageID !== msgID) return;
            document.removeEventListener("onDeviceTypeReceived", onDeviceTypeReceived);

            const deviceType = data.deviceType;
            if (deviceType !== "computer" && deviceType !== "phone") return;

            let targetNode = messageNode;
            const possibleNodes = document.querySelectorAll('[data-id*="' + CSS.escape(msgID) + '"]');
            if (possibleNodes.length > 0 && possibleNodes[0].childNodes[0]) {
                targetNode = possibleNodes[0].childNodes[0];
            }
            if (!targetNode || targetNode.getElementsByClassName("device-type-image").length > 0) {
                return;
            }

            const assets = window.__zapzapIncognitoAssets || {};
            const svgMarkup = deviceType === "computer" ? assets.computerSvg : assets.phoneSvg;
            if (!svgMarkup) return;

            const imageElement = createInlineSvgContainer(
                svgMarkup,
                "This message was sent from a " + deviceType,
                19
            );
            imageElement.className = "device-type-image";

            try {
                const topMessageNode = targetNode.parentNode.parentNode.parentNode;
                const previousNode = topMessageNode ? topMessageNode.previousElementSibling : null;
                const possibleAvatarElement = previousNode || topMessageNode;
                if (
                    possibleAvatarElement &&
                    (possibleAvatarElement.innerHTML.includes("chat-profile-picture") ||
                        possibleAvatarElement.innerHTML.includes("Open chat details"))
                ) {
                    imageElement.className += " below-profile-picture";
                }
            } catch (_) {}

            targetNode.insertBefore(imageElement, targetNode.firstChild);
        }

        document.addEventListener("onDeviceTypeReceived", onDeviceTypeReceived);
        document.dispatchEvent(
            new CustomEvent("getDeviceTypeForMessage", {
                detail: JSON.stringify({ messageID: msgID }),
            })
        );
    }

    function onNewMessageNodeAdded(messageNode) {
        let dataId = messageNode.getAttribute("data-id");
        if (!dataId && messageNode.parentElement?.parentElement?.parentElement) {
            dataId = messageNode.parentElement.parentElement.parentElement.getAttribute("data-id");
        }
        if (!dataId) return;

        const msgID = dataId.includes("_") ? dataId.split("_")[2] : dataId;
        if (!msgID) return;

        restoreViewOnceMessageIfNeeded(messageNode, msgID);
        restoreDeletedMessageIfNeeded(messageNode, msgID);
        markMessageNodeDeviceIfPossible(messageNode, msgID);
    }

    function onMainUIReady() {
        document.dispatchEvent(new CustomEvent("onMainUIReady", {}));
        dispatchOptionsUpdate(currentOptions);
    }

    function startObserver() {
        const body = document.body;
        if (!body) {
            document.addEventListener("DOMContentLoaded", startObserver, { once: true });
            return;
        }

        if (document.getElementsByClassName("two").length > 0) {
            setTimeout(onMainUIReady, 100);
        }

        const observer = new MutationObserver((mutations) => {
            for (let i = 0; i < mutations.length; i++) {
                const addedNodes = mutations[i].addedNodes;
                for (let j = 0; j < addedNodes.length; j++) {
                    const addedNode = addedNodes[j];
                    if (!addedNode || addedNode.nodeType !== 1 || !addedNode.classList) continue;

                    if (addedNode.getElementsByClassName("two").length > 0) {
                        setTimeout(onMainUIReady, 100);
                    } else if (
                        addedNode.nodeName.toLowerCase() === "div" &&
                        addedNode.classList.contains(UIClassNames.OUTER_DROPDOWN_CLASS)
                    ) {
                        setTimeout(() => {
                            document.dispatchEvent(new CustomEvent("onDropdownOpened", {}));
                        }, 200);
                    }

                    const msgNodes = [];
                    if (
                        addedNode.childNodes[0] &&
                        addedNode.childNodes[0].getAttribute &&
                        (addedNode.childNodes[0].getAttribute("data-testid") || "").startsWith("conv-msg")
                    ) {
                        msgNodes.push(addedNode);
                    }
                    if (addedNode.querySelectorAll) {
                        msgNodes.push(...addedNode.querySelectorAll('[data-testid^="conv-msg"]'));
                    }
                    for (let k = 0; k < msgNodes.length; k++) {
                        onNewMessageNodeAdded(msgNodes[k]);
                    }
                }
            }
        });

        observer.observe(body, { childList: true, subtree: true });
    }

    startObserver();
})();
