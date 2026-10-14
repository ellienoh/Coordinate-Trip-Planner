import { useState } from "react";
import styles from "./Avatar.module.css";

interface Props {
    name: string;
    src?: string | null;
    size?: number;
}

export default function Avatar({ name, src, size = 80 }: Props) {
    const [loaded_src, set_loaded_src] = useState<string | null>(null);
    const show_image = !!src && loaded_src === src;

    /* 
        if the image sends an error, its falls back to the default avatar.
        Maybe we can remove the image from db if it fails to load, but for now we just don't show it.
        Also, we can add a default avatar image in the future if we want to.
    */

    return (
        <div
            className={styles.avatar}
            style={{ width: size, height: size, fontSize: size * 0.45 }}
        >
            {!show_image && (name ? name[0].toUpperCase() : "")}
            {src && (
                <img
                    src={src}
                    alt=""
                    className={styles.avatar_image}
                    style={{ opacity: show_image ? 1 : 0 }}
                    onLoad={() => set_loaded_src(src)}
                    onError={() => set_loaded_src(null)}
                />
            )}
        </div>
    );
}