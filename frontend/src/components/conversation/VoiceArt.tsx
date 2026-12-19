import { memo } from "react";

// Each curve is a variation of the same ribbon. Keep the SVG static while typing.
function VoiceArt() {
  return (
    <div className="vox-art" aria-hidden="true">
      <svg className="vox-ribbons" viewBox="0 0 1200 240" preserveAspectRatio="none" fill="none">
        <defs>
          <linearGradient id="vox-spectrum">
            <stop stopColor="#37c1ff" stopOpacity="0" />
            <stop offset=".18" stopColor="#389cff" />
            <stop offset=".39" stopColor="#7a68ff" />
            <stop offset=".58" stopColor="#764aff" />
            <stop offset=".79" stopColor="#ec7cdb" />
            <stop offset="1" stopColor="#fba4ce" stopOpacity="0" />
          </linearGradient>
        </defs>
        <g stroke="url(#vox-spectrum)" strokeWidth="1">
          {Array.from({ length: 38 }, (_, i) => {
            const n = i / 37;
            return <path key={i} opacity={0.15 + n * 0.23}
              d={`M0 120 C230 ${196-134*n} 225 ${-55+326*n} 426 ${114+11*n} S652 ${-15+240*n} 798 ${141-48*n} S1000 ${-64+338*n} 1200 122`} />;
          })}
        </g>
      </svg>
      <div className="vox-orb">
        <div className="vox-orb-light" />
        <div className="vox-bars">
          {[11, 23, 42, 29, 58, 38, 21, 31, 12].map((height,i) =>
            <i key={i} style={{ height: height + "%", animationDelay: (-i * .24) + "s" }} />
          )}
        </div>
      </div>
    </div>
  );
}

export default memo(VoiceArt);
