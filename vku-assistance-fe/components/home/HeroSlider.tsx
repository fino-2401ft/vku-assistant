"use client";

import { useEffect, useState } from "react";
import { openChat } from "@/lib/chat-events";
import { ArrowLeftIcon, ArrowRightIcon } from "../icons";

const SLIDES = [
  {
    eyebrow: "AI-powered student support",
    title: "Ask VKU Assistant anything",
    text: "Instant answers about academic regulations, academic affairs and tuition fees — available 24/7.",
    cta: "Start chatting",
    question: undefined as string | undefined,
    bg: "from-vku-navy via-vku-navy to-vku-red",
  },
  {
    eyebrow: "Tuition fees",
    title: "Tuition fees made clear",
    text: "Look up tuition rates by semester, academic year and program — with the official notice as the source.",
    cta: "Ask about tuition",
    question: "What is the tuition fee for the current semester?",
    bg: "from-vku-red via-vku-red-dark to-vku-navy",
  },
  {
    eyebrow: "Academic regulations",
    title: "Know your academic regulations",
    text: "Credits, examinations, graduation requirements, English proficiency and more — explained simply.",
    cta: "Ask about regulations",
    question: "What are the requirements to graduate?",
    bg: "from-vku-navy-dark via-vku-navy to-vku-orange",
  },
];

export function HeroSlider() {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return;
    const id = setInterval(() => setIndex((i) => (i + 1) % SLIDES.length), 6000);
    return () => clearInterval(id);
  }, [paused]);

  const go = (d: number) => setIndex((i) => (i + d + SLIDES.length) % SLIDES.length);

  return (
    <section
      className="relative h-[420px] overflow-hidden md:h-[480px]"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      aria-roledescription="carousel"
    >
      {SLIDES.map((s, i) => (
        <div
          key={s.title}
          className={`absolute inset-0 bg-gradient-to-r ${s.bg} transition-opacity duration-700 ${
            i === index ? "opacity-100" : "pointer-events-none opacity-0"
          }`}
          aria-hidden={i !== index}
        >
          {/* decorative shapes */}
          <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-white/5" />
          <div className="absolute -bottom-32 right-40 h-80 w-80 rounded-full bg-vku-yellow/10" />
          <div className="relative mx-auto flex h-full max-w-7xl flex-col justify-center px-4 text-white">
            <span className="mb-3 w-fit rounded-full bg-vku-yellow px-3 py-1 text-xs font-bold uppercase tracking-wider text-vku-navy">
              {s.eyebrow}
            </span>
            <h1 className="max-w-2xl text-4xl font-extrabold leading-tight md:text-5xl">{s.title}</h1>
            <p className="mt-4 max-w-xl text-lg text-white/85">{s.text}</p>
            <button
              onClick={() => openChat(s.question)}
              className="mt-8 w-fit rounded-full bg-white px-6 py-3 font-bold text-vku-red shadow-lg transition hover:bg-vku-yellow hover:text-vku-navy"
            >
              {s.cta} →
            </button>
          </div>
        </div>
      ))}

      <button
        onClick={() => go(-1)}
        className="absolute left-3 top-1/2 hidden -translate-y-1/2 rounded-full bg-white/15 p-2 text-white hover:bg-white/30 md:block"
        aria-label="Previous slide"
      >
        <ArrowLeftIcon />
      </button>
      <button
        onClick={() => go(1)}
        className="absolute right-3 top-1/2 hidden -translate-y-1/2 rounded-full bg-white/15 p-2 text-white hover:bg-white/30 md:block"
        aria-label="Next slide"
      >
        <ArrowRightIcon />
      </button>
      <div className="absolute bottom-6 left-1/2 flex -translate-x-1/2 gap-2">
        {SLIDES.map((s, i) => (
          <button
            key={s.title}
            onClick={() => setIndex(i)}
            className={`h-2.5 rounded-full transition-all ${i === index ? "w-8 bg-vku-yellow" : "w-2.5 bg-white/50"}`}
            aria-label={`Go to slide ${i + 1}`}
          />
        ))}
      </div>
    </section>
  );
}
