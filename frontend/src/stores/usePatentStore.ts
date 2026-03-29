import { create } from "zustand";

interface PatentStore {
  // Search state
  isLoading: boolean;
  hasData: boolean;
  patentCount: number;
  clusterCount: number;

  // Active filters — these propagate to ALL views
  selectedClusters: number[];       // empty = show all
  selectedAssignees: string[];      // empty = show all
  selectedCpcGroups: string[];      // empty = show all
  selectedCountries: string[];      // empty = show all
  yearRange: [number, number] | null;

  // EPO credentials (session-only)
  epoKey: string | null;
  epoSecret: string | null;

  // UI state
  hoveredPatentId: string | null;
  hoveredAssignee: string | null;
  selectedPatentId: string | null;
  colorMode: "cluster" | "cpc_group" | "assignee" | "year";
  timelineMode: "cpc" | "cluster";
  showCrossDomain: boolean;

  // Actions
  setLoading: (loading: boolean) => void;
  setSearchResult: (count: number, clusters: number) => void;
  toggleCluster: (id: number) => void;
  setSelectedClusters: (ids: number[]) => void;
  toggleAssignee: (name: string) => void;
  setSelectedAssignees: (names: string[]) => void;
  setSelectedCpcGroups: (groups: string[]) => void;
  toggleCountry: (code: string) => void;
  setSelectedCountries: (codes: string[]) => void;
  setYearRange: (range: [number, number] | null) => void;
  setHoveredPatent: (id: string | null) => void;
  setHoveredAssignee: (name: string | null) => void;
  setSelectedPatent: (id: string | null) => void;
  setColorMode: (mode: "cluster" | "cpc_group" | "assignee" | "year") => void;
  setTimelineMode: (mode: "cpc" | "cluster") => void;
  setShowCrossDomain: (show: boolean) => void;
  setEpoCredentials: (key: string, secret: string) => void;
  clearEpoCredentials: () => void;
  clearFilters: () => void;
  reset: () => void;
}

export const usePatentStore = create<PatentStore>((set) => ({
  isLoading: false,
  hasData: false,
  patentCount: 0,
  clusterCount: 0,

  selectedClusters: [],
  selectedAssignees: [],
  selectedCpcGroups: [],
  selectedCountries: [],
  yearRange: null,

  epoKey: sessionStorage.getItem("epo_key"),
  epoSecret: sessionStorage.getItem("epo_secret"),

  hoveredPatentId: null,
  hoveredAssignee: null,
  selectedPatentId: null,
  colorMode: "cluster",
  timelineMode: "cpc",
  showCrossDomain: false,

  setLoading: (loading) => set({ isLoading: loading }),
  setSearchResult: (count, clusters) =>
    set({ hasData: true, patentCount: count, clusterCount: clusters }),

  toggleCluster: (id) =>
    set((s) => ({
      selectedClusters: s.selectedClusters.includes(id)
        ? s.selectedClusters.filter((c) => c !== id)
        : [...s.selectedClusters, id],
    })),
  setSelectedClusters: (ids) => set({ selectedClusters: ids }),

  toggleAssignee: (name) =>
    set((s) => ({
      selectedAssignees: s.selectedAssignees.includes(name)
        ? s.selectedAssignees.filter((a) => a !== name)
        : [...s.selectedAssignees, name],
    })),
  setSelectedAssignees: (names) => set({ selectedAssignees: names }),
  setSelectedCpcGroups: (groups) => set({ selectedCpcGroups: groups }),
  toggleCountry: (code) =>
    set((s) => ({
      selectedCountries: s.selectedCountries.includes(code)
        ? s.selectedCountries.filter((c) => c !== code)
        : [...s.selectedCountries, code],
    })),
  setSelectedCountries: (codes) => set({ selectedCountries: codes }),
  setYearRange: (range) => set({ yearRange: range }),

  setHoveredPatent: (id) => set({ hoveredPatentId: id }),
  setHoveredAssignee: (name) => set({ hoveredAssignee: name }),
  setSelectedPatent: (id) => set({ selectedPatentId: id }),
  setColorMode: (mode) => set({ colorMode: mode }),
  setTimelineMode: (mode) => set({ timelineMode: mode }),
  setShowCrossDomain: (show) => set({ showCrossDomain: show }),

  setEpoCredentials: (key, secret) => {
    sessionStorage.setItem("epo_key", key);
    sessionStorage.setItem("epo_secret", secret);
    set({ epoKey: key, epoSecret: secret });
  },
  clearEpoCredentials: () => {
    sessionStorage.removeItem("epo_key");
    sessionStorage.removeItem("epo_secret");
    set({ epoKey: null, epoSecret: null });
  },

  clearFilters: () =>
    set({
      selectedClusters: [],
      selectedAssignees: [],
      selectedCpcGroups: [],
      selectedCountries: [],
      yearRange: null,
    }),
  reset: () =>
    set({
      hasData: false,
      patentCount: 0,
      clusterCount: 0,
      selectedClusters: [],
      selectedAssignees: [],
      selectedCpcGroups: [],
      selectedCountries: [],
      yearRange: null,
      hoveredPatentId: null,
      hoveredAssignee: null,
      selectedPatentId: null,
      showCrossDomain: false,
    }),
}));
