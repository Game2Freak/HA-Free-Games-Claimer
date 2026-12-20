// SPDX-License-Identifier: GPL-3.0-only
import {useEffect, useState} from "react";
import {browser} from "wxt/browser";
import {KEY} from "./haSnapshot";
export default function MonitorSwitch() {
    const [on,setOn] = useState(false);
    const [message,setMessage] = useState("");
    const [ready,setReady] = useState(false);
    useEffect(() => {
        browser.storage.local.get(KEY).then(value => {setOn(value[KEY] === true); setReady(true);})
            .catch(() => setMessage("Unable to load reporting preference."));
    }, []);
    async function toggle() {
        setReady(false);
        try {
            if (!on && !await browser.permissions.request({permissions:["nativeMessaging"]})) {
                setMessage("Reporting permission not granted."); return;
            }
            await browser.storage.local.set({[KEY]: !on});
            setOn(!on);
            setMessage(on ? "Reporting disabled. Earlier reports may remain on the local host." : "Reporting enabled. The separately configured local host must be available.");
        } catch { setMessage("Could not change reporting preference."); }
        finally { setReady(true); }
    }
    return <section aria-label="Home Assistant reporting">
        <p>Optional local Home Assistant reporting: store status, timestamps, and game titles only. No passwords, cookies, redemption codes or raw errors.</p>
        <button type="button" disabled={!ready} onClick={() => void toggle()}>{on ? "Disable HA reporting" : "Enable HA reporting"}</button>
        <p role="status">{message}</p>
    </section>;
}
