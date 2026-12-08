import { forwardRef } from 'react'
import { Controller, useFormContext } from 'react-hook-form'
import { clsx } from 'clsx'
import { Input } from '../common/Input'
import { Select } from '../common/Select'
import { Textarea } from './Textarea'

export function FormField({
  name,
  label,
  type = 'text', // 'text' | 'email' | 'password' | 'number' | 'tel' | 'url' | 'select' | 'textarea' | 'date' | 'datetime-local'
  placeholder,
  options = [],
  required = false,
  disabled = false,
  readOnly = false,
  error,
  hint,
  className = '',
  inputClassName = '',
  labelClassName = '',
  defaultValue,
  render,
  validate,
  ...props
}) {
  const { control, formState: { errors } } = useFormContext()
  const fieldError = error || errors[name]?.message

  const baseProps = {
    name,
    label,
    placeholder,
    required,
    disabled,
    readOnly,
    error: fieldError,
    hint: !fieldError ? hint : undefined,
    className: clsx('w-full', className),
    ...props,
  }

  if (render) {
    return (
      <Controller
        name={name}
        control={control}
        defaultValue={defaultValue}
        rules={validate ? { validate } : undefined}
        render={({ field }) => render({ ...field, ...baseProps })}
      />
    )
  }

  switch (type) {
    case 'select':
      return (
        <Controller
          name={name}
          control={control}
          defaultValue={defaultValue}
          rules={validate ? { validate } : undefined}
          render={({ field }) => (
            <Select
              {...baseProps}
              options={options}
              value={field.value}
              onChange={e => field.onChange(e.target.value)}
              onBlur={field.onBlur}
              inputClassName={inputClassName}
            />
          )}
        />
      )
    case 'textarea':
      return (
        <Controller
          name={name}
          control={control}
          defaultValue={defaultValue}
          rules={validate ? { validate } : undefined}
          render={({ field }) => (
            <Textarea
              {...baseProps}
              value={field.value}
              onChange={e => field.onChange(e.target.value)}
              onBlur={field.onBlur}
              inputClassName={inputClassName}
            />
          )}
        />
      )
    default:
      return (
        <Controller
          name={name}
          control={control}
          defaultValue={defaultValue}
          rules={validate ? { validate } : undefined}
          render={({ field }) => (
            <Input
              {...baseProps}
              type={type}
              value={field.value}
              onChange={e => field.onChange(e.target.value)}
              onBlur={field.onBlur}
              inputClassName={inputClassName}
            />
          )}
        />
      )
  }
}

// Convenience components for common field types
export function FormTextField({ ...props }) {
  return <FormField type="text" {...props} />
}

export function FormEmailField({ ...props }) {
  return <FormField type="email" {...props} />
}

export function FormPasswordField({ ...props }) {
  return <FormField type="password" {...props} />
}

export function FormNumberField({ min, max, step, ...props }) {
  return <FormField type="number" min={min} max={max} step={step} {...props} />
}

export function FormSelectField({ ...props }) {
  return <FormField type="select" {...props} />
}

export function FormTextareaField({ rows = 4, ...props }) {
  return <FormField type="textarea" rows={rows} {...props} />
}

export function FormDateField({ ...props }) {
  return <FormField type="date" {...props} />
}

export function FormDateTimeField({ ...props }) {
  return <FormField type="datetime-local" {...props} />
}