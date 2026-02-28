"use client";

import clsx from "clsx";

export interface StudioTimelineStep {
  id: string;
  title: string;
  hint: string;
  active?: boolean;
  done?: boolean;
}

interface Props {
  steps: StudioTimelineStep[];
}

export function StudioTimeline({ steps }: Props) {
  return (
    <ol className="studio-timeline" aria-label="制作流程时间线">
      {steps.map((step, idx) => (
        <li
          key={step.id}
          className={clsx(
            "studio-timeline__item",
            step.active && "is-active",
            step.done && "is-done",
          )}
        >
          <span className="studio-timeline__dot" aria-hidden />
          <div className="studio-timeline__content">
            <p className="studio-timeline__title">{step.title}</p>
            <p className="studio-timeline__hint">{step.hint}</p>
          </div>
          {idx < steps.length - 1 ? <span className="studio-timeline__line" aria-hidden /> : null}
        </li>
      ))}
    </ol>
  );
}
