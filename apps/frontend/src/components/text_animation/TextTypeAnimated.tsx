"use client";

import TextType from "./TextType";

export default function TextTypeAnimated({
  text,
  speed = 50,
  className,
  onSentenceComplete,
}: {
  text: string;
  speed?: number;
  className?: string;
  onSentenceComplete?: () => void;
}) {
  return (
    <TextType
      className={className}
      text={[text]}
      typingSpeed={speed}
      pauseDuration={1500}
      showCursor
      cursorCharacter="|"
      variableSpeed={false}
      onSentenceComplete={onSentenceComplete ?? (() => {})}
    />
  );
}
