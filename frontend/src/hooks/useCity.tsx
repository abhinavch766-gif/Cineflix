import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../api/client";
import type { City } from "../types";

interface CityContextValue {
  cities: City[];
  selectedCityId: number | null;
  selectedCity: City | null;
  setSelectedCityId: (id: number | null) => void;
}

const CityContext = createContext<CityContextValue | null>(null);

export function CityProvider({ children }: { children: React.ReactNode }) {
  const [cities, setCities] = useState<City[]>([]);
  const [selectedCityId, setSelectedCityIdState] = useState<number | null>(() => {
    const saved = localStorage.getItem("cineflix_city_id");
    return saved ? Number(saved) : null;
  });

  useEffect(() => {
    api
      .get<City[]>("/theatres/cities/")
      .then((res) => {
        setCities(res.data);
        if (!selectedCityId && res.data.length > 0) {
          setSelectedCityIdState(res.data[0].id);
          localStorage.setItem("cineflix_city_id", String(res.data[0].id));
        }
      })
      .catch(() => {});
  }, []);

  const setSelectedCityId = (id: number | null) => {
    setSelectedCityIdState(id);
    if (id !== null) {
      localStorage.setItem("cineflix_city_id", String(id));
    } else {
      localStorage.removeItem("cineflix_city_id");
    }
  };

  const selectedCity = cities.find((c) => c.id === selectedCityId) || null;

  return (
    <CityContext.Provider value={{ cities, selectedCityId, selectedCity, setSelectedCityId }}>
      {children}
    </CityContext.Provider>
  );
}

export function useCity() {
  const ctx = useContext(CityContext);
  if (!ctx) throw new Error("useCity must be used inside CityProvider");
  return ctx;
}
