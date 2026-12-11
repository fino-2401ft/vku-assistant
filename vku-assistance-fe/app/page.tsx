import { AboutStats } from "@/components/home/AboutStats";
import { Documents } from "@/components/home/Documents";
import { HeroSlider } from "@/components/home/HeroSlider";
import { HowItWorks } from "@/components/home/HowItWorks";
import { QuickLinks } from "@/components/home/QuickLinks";
import { Topics } from "@/components/home/Topics";

export default function Home() {
  return (
    <>
      <HeroSlider />
      <QuickLinks />
      <AboutStats />
      <Topics />
      <HowItWorks />
      <Documents />
    </>
  );
}
