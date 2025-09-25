'use client';

import { useEffect, useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { BrainCircuit, Loader2, BarChart, FileText, Sparkles } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Select, SelectTrigger, SelectContent, SelectItem, SelectValue } from '@/components/ui/select';
import { useToast } from '@/hooks/use-toast';
import { indiaStates, getDistrictsByState } from '@/lib/india';

import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

const formSchema = z.object({
  location: z.string().min(1, 'Location is required'),
  timeHorizon: z.string().min(1, 'Time horizon is required'),
  rainfall: z.coerce.number().min(0),
  groundwaterLevel: z.coerce.number().min(0),
  usage: z.coerce.number().min(0),
});

export default function ForecastClient() {
  const { toast } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [forecastData, setForecastData] = useState<any[]>([]);
  const [summary, setSummary] = useState<string | null>(null);
  const [selectedState, setSelectedState] = useState<string>('');
  const [selectedDistrict, setSelectedDistrict] = useState<string>('');
  const availableDistricts = useMemo(() => getDistrictsByState(selectedState), [selectedState]);

  const form = useForm<z.infer<typeof formSchema>>({
    resolver: zodResolver(formSchema),
    defaultValues: { location: '', timeHorizon: '', rainfall: 0, groundwaterLevel: 0, usage: 0 },
  });

  // Keep `location` in sync as "District, State" when both are chosen
  useEffect(() => {
    const composed = selectedState && selectedDistrict ? `${selectedDistrict}, ${selectedState}` : '';
    form.setValue('location', composed, { shouldValidate: true, shouldDirty: true });
  }, [selectedState, selectedDistrict]);

  async function onSubmit(values: z.infer<typeof formSchema>) {
    setIsLoading(true);
    setForecastData([]);
    setSummary(null);

    try {
      const res = await fetch("http://localhost:8000/forecast", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(values),
      });
      const result = await res.json();

      setForecastData(result.trend || []);
      setSummary(result.explanation);
    } catch (error) {
      console.error(error);
      toast({
        variant: "destructive",
        title: "Error",
        description: "Forecast failed. Please try again.",
      });
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="container py-8 animate-fade-in-up">
      <div className="max-w-5xl mx-auto">
        <div className="mb-8 text-center">
          <h1 className="text-3xl font-black sm:text-5xl bg-clip-text text-transparent bg-gradient-to-r from-white to-white/70">
            Groundwater AI Forecast
          </h1>
          <p className="text-muted-foreground mt-4 max-w-2xl mx-auto">
            Enter recent hydrological and usage data to forecast groundwater availability.
          </p>
        </div>

        <Card className="glass-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BrainCircuit /> Input Parameters
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Form {...form}>
              <form onSubmit={form.handleSubmit(onSubmit)} className="grid gap-6 md:grid-cols-2">
                <FormItem>
                  <FormLabel>State</FormLabel>
                  <Select onValueChange={(value) => { setSelectedState(value); setSelectedDistrict(''); }} value={selectedState}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select state" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      {indiaStates.map((state) => (
                        <SelectItem key={state} value={state}>{state}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </FormItem>

                <FormItem>
                  <FormLabel>District/City</FormLabel>
                  <Select onValueChange={(value) => setSelectedDistrict(value)} value={selectedDistrict} disabled={!selectedState}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder={selectedState ? 'Select district' : 'Select state first'} />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      {availableDistricts.map((district) => (
                        <SelectItem key={district} value={district}>{district}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </FormItem>

                <FormField control={form.control} name="timeHorizon" render={({ field }) => (
                  <FormItem>
                    <FormLabel>Time Horizon</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select horizon" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="1_month">1 Month</SelectItem>
                        <SelectItem value="3_months">3 Months</SelectItem>
                        <SelectItem value="6_months">6 Months</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )} />

                <FormField control={form.control} name="rainfall" render={({ field }) => (
                  <FormItem>
                    <FormLabel>Recent Rainfall (mm)</FormLabel>
                    <FormControl>
                      <Input 
                        type="number" 
                        value={field.value || ''} 
                        onChange={(e) => field.onChange(e.target.value)}
                        placeholder="0"
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )} />

                <FormField control={form.control} name="groundwaterLevel" render={({ field }) => (
                  <FormItem>
                    <FormLabel>Current Groundwater Level (m)</FormLabel>
                    <FormControl>
                      <Input 
                        type="number" 
                        value={field.value || ''} 
                        onChange={(e) => field.onChange(e.target.value)}
                        placeholder="0"
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )} />

                <FormField control={form.control} name="usage" render={({ field }) => (
                  <FormItem>
                    <FormLabel>Water Usage (liters/day)</FormLabel>
                    <FormControl>
                      <Input 
                        type="number" 
                        value={field.value || ''} 
                        onChange={(e) => field.onChange(e.target.value)}
                        placeholder="0"
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )} />

                {/* Hidden field to preserve schema contract without affecting layout */}
                <div className="hidden">
                  <FormField control={form.control} name="location" render={({ field }) => (
                    <input type="hidden" {...field} />
                  )} />
                </div>

                <Button type="submit" disabled={isLoading} className="col-span-2 w-full bg-primary/90 hover:bg-primary">
                  {isLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : "Get Forecast"}
                </Button>
              </form>
            </Form>
          </CardContent>
        </Card>

        {forecastData.length > 0 && (
          <Card className="mt-8 glass-card animate-fade-in">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BarChart /> Forecast Results
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={forecastData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis dataKey="date" stroke="#aaa" />
                  <YAxis stroke="#aaa" />
                  <Tooltip />
                  <Line type="monotone" dataKey="groundwater" stroke="#20d0ce" strokeWidth={3} dot={false} />
                </LineChart>
              </ResponsiveContainer>
              <p className="text-muted-foreground mt-4">{summary}</p>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
